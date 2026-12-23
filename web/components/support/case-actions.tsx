"use client";
// What the welfare team can do with a case beyond notes (B6): hand it to a colleague, refer it to
// an outside agency or a leader, let one more person see it for a while, see who opened it, and
// reopen a closed case. Rasikh records a referral; the team makes it by the agency's own route.

import { useState } from "react";
import { ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select, TextArea, useWhen } from "@/components/ui/page";
import { useSaySupport } from "@/components/support/bits";
import { useT } from "@/components/i18n-provider";
import { AGENCIES, ESCALATE_TO, STAGES, key, safeguardingApi, type Agency, type Case, type EscalateTo, type Opened, type Stage } from "@/lib/safeguarding";

type Panel = "investigate" | "refer" | "assign" | "access" | "log";

export function CaseActions({ c, onCase }: { c: Case; onCase: (c: Case) => void }) {
  const t = useT();
  const say = useSaySupport();
  const when = useWhen();
  const id = c.concern_id;
  const [panel, setPanel] = useState<Panel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [to, setTo] = useState<EscalateTo>("external_agency");
  const [person, setPerson] = useState("");
  const [body, setBody] = useState<Agency>(c.report_now ? "scap" : "aman");
  const next = STAGES.find((s) => !c.investigation.includes(s)) ?? "finished";
  const [stage, setStage] = useState<Stage>(next);
  const [agency, setAgency] = useState("");
  const [reference, setReference] = useState("");
  const [note, setNote] = useState("");
  const [log, setLog] = useState<Opened[] | null>(null);
  const staff = c.staff ?? [];
  const withRole = (r: string) => staff.filter((s) => s.roles.includes(r));

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try {
      await action();
      onCase(await safeguardingApi.case(id));
      setPanel(null); setNote(""); setPerson(""); setAgency(""); setReference("");
    } catch (e) { setError(say(e)); }
  }
  async function show(p: Panel) {
    setError(null); setPerson(""); setNote("");
    setPanel(panel === p ? null : p);
    if (p === "log") safeguardingApi.accessLog(id).then(setLog, (e) => setError(say(e)));
  }
  const people = (rows: typeof staff, label: string) => (
    <Select label={label} value={person} onChange={(e) => setPerson(e.target.value)}>
      <option value="">{t("b6.act.choosePerson")}</option>
      {rows.map((s) => <option key={s.person_id} value={s.person_id}>{s.name}</option>)}
    </Select>
  );

  if (c.status === "closed") {
    return (
      <Surface className="flex flex-col gap-4 p-5">
        <h2 className="text-xl font-semibold text-heading">{t("b6.act.reopenTitle")}</h2>
        <TextArea label={t("b6.act.reopenWhy")} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />
        <ErrorNote message={error} />
        <span><Btn tone="outline" disabled={!note.trim()} onClick={() => run(() => safeguardingApi.reopen(id, note))}>{t("b6.act.reopen")}</Btn></span>
      </Surface>
    );
  }
  const tabs: Panel[] = [...(c.category === "staff_allegation" ? ["investigate" as const] : []), "refer", "assign", "access", "log"];
  return (
    <Surface className="flex flex-col gap-4 p-5">
      <h2 className="text-xl font-semibold text-heading">{t("b6.act.title")}</h2>
      <div className="flex flex-wrap gap-2">
        {tabs.map((p) => <Btn key={p} tone="outline" aria-expanded={panel === p} onClick={() => show(p)}>{t(`b6.act.open.${p}`)}</Btn>)}
      </div>
      {c.category === "staff_allegation" && <p>{t("b6.act.investigateRule")}</p>}
      {panel === "investigate" && (
        <div className="flex flex-col gap-4">
          <Select label={t("b6.act.stage")} value={stage} onChange={(e) => setStage(e.target.value as Stage)}>
            {STAGES.map((s) => <option key={s} value={s} disabled={s !== "started" && c.investigation.length === 0}>{t(`b6.stage.${key(s)}`)}</option>)}
          </Select>
          <TextArea label={t("b6.act.stageNote")} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />
          <span><Btn disabled={!note.trim()} onClick={() => run(() => safeguardingApi.investigate(id, stage, note))}>{t("b6.act.recordStage")}</Btn></span>
        </div>
      )}
      {panel === "refer" && (
        <div className="flex flex-col gap-4">
          <Select label={t("b6.act.referTo")} value={to} onChange={(e) => { setTo(e.target.value as EscalateTo); setPerson(""); }}>
            {ESCALATE_TO.map((x) => <option key={x} value={x}>{t(`b6.to.${key(x)}`)}</option>)}
          </Select>
          {to === "external_agency" ? (
            <>
              <Select label={t("b6.act.agency")} value={body} onChange={(e) => setBody(e.target.value as Agency)}>
                {AGENCIES.map((a) => <option key={a} value={a}>{t(`protection.agency.${a}`)}</option>)}
              </Select>
              {body === "ministry" || c.category !== "staff_allegation" ? null : <p className="text-sm text-muted-foreground">{t("b6.act.approvalFirst")}</p>}
              {body === "other" && <Field label={t("b6.act.agencyName")} maxLength={120} value={agency} onChange={(e) => setAgency(e.target.value)} />}
              <Field label={t("b6.act.reference")} hint={t("b6.act.referenceHint")} maxLength={80} dir="ltr" value={reference} onChange={(e) => setReference(e.target.value)} />
            </>
          ) : people(withRole(to === "school_leader" ? "school_leader" : "welfare_team"), t("b6.act.person"))}
          <TextArea label={t("b6.act.referWhy")} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />
          <p className="text-sm text-muted-foreground">{t("b6.act.referNote")}</p>
          <span><Btn disabled={!note.trim() || (to === "external_agency" ? body === "other" && agency.trim().length < 2 : !person)}
            onClick={() => run(() => safeguardingApi.escalate(id, { to, note, ...(to === "external_agency" ? { agency_key: body, ...(body === "other" ? { agency } : {}), reference: reference.trim() || undefined } : { to_person: person }) }))}>{t("b6.act.refer")}</Btn></span>
        </div>
      )}
      {panel === "assign" && (
        <div className="flex flex-col gap-4">
          {c.assigned_to && <p>{t("b6.act.assignedNow")} <bdi>{c.assigned_to}</bdi></p>}
          {people(withRole("welfare_team"), t("b6.act.assignTo"))}
          <span><Btn disabled={!person} onClick={() => run(() => safeguardingApi.triage(id, c.category, c.urgency, person))}>{t("b6.act.assign")}</Btn></span>
        </div>
      )}
      {panel === "access" && (
        <div className="flex flex-col gap-4">
          {c.grants && c.grants.some((g) => g.active) && (
            <ul className="flex flex-col gap-2">
              {c.grants.filter((g) => g.active).map((g) => (
                <li key={g.grant_id} className="flex flex-wrap items-center justify-between gap-3">
                  <span><bdi>{g.person}</bdi> · {t("b6.act.until", { date: when(g.expires_at) })}</span>
                  <Btn tone="outline" onClick={() => run(() => safeguardingApi.revoke(g.grant_id))}>{t("b6.act.revoke")}</Btn>
                </li>
              ))}
            </ul>
          )}
          {people(staff.filter((s) => !s.roles.includes("welfare_team")), t("b6.act.letSee"))}
          <Field label={t("b6.act.whySee")} minLength={5} maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} />
          <span><Btn disabled={!person || note.trim().length < 5} onClick={() => run(() => safeguardingApi.grant(id, person, note))}>{t("b6.act.give")}</Btn></span>
        </div>
      )}
      {panel === "log" && (log ? (
        <ul className="flex flex-col gap-1">{log.map((x, i) => <li key={i}>{when(x.at, true)} · <bdi>{x.person}</bdi> · {t(`b6.act.why.${key(x.why)}`)}</li>)}</ul>
      ) : <p className="text-muted-foreground">{t("common.loading")}</p>)}
      <ErrorNote message={error} />
    </Surface>
  );
}
