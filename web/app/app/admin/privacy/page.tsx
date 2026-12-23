"use client";

// Rasikh staff only: the permits that allow children's data (PDPPL Article 16) and the breach
// register with its 72-hour clock (Article 14). A permit is a legal fact, so recording one is the
// only way real pupils can be added; nothing here can switch that gate off.

import { useState, type FormEvent } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { PageHead, Select, TextArea, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { useMe } from "@/lib/session";
import { formKey, staffApi, type Breach, type BreachStep, type Directory, type Permit } from "@/lib/staff-api";
import { useLoad } from "@/lib/use-load";
import { camel } from "@/lib/rasikh";

type Act = (action: () => Promise<unknown>) => Promise<boolean>;
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Qatar" });

export default function StaffPrivacy() {
  const t = useT();
  const { me } = useMe();
  if (me.role !== "admin") return <PageHead title={t("staff.privacyTitle")} intro={t("staff.only")} />;
  return <Inner />;
}

function Inner() {
  const t = useT();
  const { data, error, act } = useLoad(async () => {
    const [dir, permits, breaches] = await Promise.all([staffApi.directory(), staffApi.permits(), staffApi.breaches()]);
    return { dir, permits: permits.permits, ...breaches };
  }, []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("staff.privacyTitle")} intro={t("staff.privacyIntro")} back={{ href: "/app/admin/schools", label: t("staff.schoolsTitle") }} />
      <ErrorNote message={error} />
      {!data && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {data && (
        <>
          <Card>
            <h2 className="mb-1 text-xl font-semibold text-heading">{t("staff.permits")}</h2>
            <p className="mb-3 max-w-2xl text-sm text-muted-foreground">{t("staff.permitsIntro")}</p>
            {data.permits.length === 0 && <p>{t("staff.noPermits")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {data.permits.map((p) => <PermitRow key={p.id} p={p} dir={data.dir} act={act} />)}
            </ul>
            <NewPermit dir={data.dir} act={act} />
          </Card>
          <Card>
            <h2 className="mb-1 text-xl font-semibold text-heading">{t("staff.breaches")}</h2>
            <p className="mb-3 max-w-2xl text-sm text-muted-foreground">{t("staff.breachesIntro")}</p>
            {data.breaches.length === 0 && <p>{t("staff.noBreaches")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {data.breaches.map((b) => <BreachRow key={b.id} b={b} urgent={data.needing_action.find((n) => n.breach === b.id)?.past_deadline} act={act} />)}
            </ul>
            <NewBreach dir={data.dir} act={act} />
          </Card>
        </>
      )}
    </div>
  );
}

function useCovers(dir: Directory) {
  const t = useT();
  const locale = useLocale();
  const say = (x?: { name: string; name_ar: string | null }) => (x ? (locale === "ar" && x.name_ar ? x.name_ar : x.name) : "");
  return {
    say,
    of: (p: Permit) => (p.organisation_id ? say(dir.schools.find((s) => s.id === p.organisation_id)) : p.authority_id ? say(dir.authorities.find((a) => a.id === p.authority_id)) : t("staff.everySchool")),
  };
}

function PermitRow({ p, dir, act }: { p: Permit; dir: Directory; act: Act }) {
  const t = useT();
  const when = useWhen();
  const covers = useCovers(dir);
  const [reason, setReason] = useState("");
  const state = p.revoked ? "revoked" : p.expires_on && p.expires_on < today() ? "expired" : "valid";
  return (
    <li className="py-3">
      <h3 className="font-semibold text-heading"><bdi>{p.reference}</bdi> <span className={`text-sm font-normal ${state === "valid" ? "text-success" : "text-danger"}`}>({t(`staff.permitState.${state}`)})</span></h3>
      <p className="text-sm text-muted-foreground">
        {t("staff.permitLine", { holder: p.holder, covers: covers.of(p), from: when(p.granted_on) })} {p.expires_on ? t("staff.permitUntil", { date: when(p.expires_on) }) : t("staff.permitNoEnd")}
      </p>
      {!p.revoked && (
        <details>
          <summary className="inline-flex min-h-11 cursor-pointer items-center text-sm underline">{t("staff.revoke")}</summary>
          <p className="mb-2 text-sm">{t("staff.revokeWarn")}</p>
          <form onSubmit={(e) => { e.preventDefault(); void act(() => staffApi.revokePermit(p.id, reason)); }} className="flex flex-wrap items-end gap-3">
            <div className="min-w-56 flex-1"><Field label={t("staff.why")} required minLength={3} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} /></div>
            <Button type="submit" variant="danger">{t("staff.revoke")}</Button>
          </form>
        </details>
      )}
    </li>
  );
}

function NewPermit({ dir, act }: { dir: Directory; act: Act }) {
  const t = useT();
  const { say } = useCovers(dir);
  const [f, setF] = useState({ reference: "", holder: "", granted_on: "", expires_on: "", covers: "" });
  const [key, setKey] = useState(formKey);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault();
    const [kind, id] = f.covers.split(":");
    const ok = await act(() => staffApi.addPermit({
      reference: f.reference, holder: f.holder, granted_on: f.granted_on, expires_on: f.expires_on || null,
      authority_id: kind === "a" ? id : null, organisation_id: kind === "s" ? id : null,
    }, key));
    if (ok) { setF({ reference: "", holder: "", granted_on: "", expires_on: "", covers: "" }); setKey(formKey()); }
  }
  return (
    <details className="mt-4 border-t border-border pt-3">
      <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold underline">{t("staff.newPermit")}</summary>
      <form onSubmit={submit} className="mt-2 grid gap-3 sm:grid-cols-2">
        <Field label={t("staff.reference")} hint={t("staff.referenceHint")} dir="auto" required minLength={3} maxLength={80} value={f.reference} onChange={set("reference")} />
        <Field label={t("staff.holder")} dir="auto" required minLength={2} maxLength={200} value={f.holder} onChange={set("holder")} />
        <Field label={t("staff.grantedOn")} type="date" required max={today()} value={f.granted_on} onChange={set("granted_on")} />
        <Field label={t("staff.expiresOn")} type="date" min={f.granted_on || undefined} value={f.expires_on} onChange={set("expires_on")} />
        <Select label={t("staff.coversLabel")} required value={f.covers} onChange={set("covers")}>
          <option value="">{t("staff.choose")}</option>
          {dir.authorities.map((a) => <option key={a.id} value={`a:${a.id}`}>{t("staff.allIn", { name: say(a) })}</option>)}
          {dir.schools.map((s) => <option key={s.id} value={`s:${s.id}`}>{say(s)}</option>)}
          <option value="all">{t("staff.everySchool")}</option>
        </Select>
        <Button type="submit" className="w-fit self-end">{t("staff.savePermit")}</Button>
      </form>
    </details>
  );
}

const SEVERITY = ["low", "medium", "high"] as const;

function BreachRow({ b, urgent, act }: { b: Breach; urgent?: boolean; act: Act }) {
  const t = useT();
  const when = useWhen();
  const [harm, setHarm] = useState("");
  const [why, setWhy] = useState("");
  const [ref, setRef] = useState("");
  const done: [BreachStep, string | null][] = [
    ["controllers_told", b.controllers_told_at], ["ncsa_notified", b.ncsa_notified_at], ["people_notified", b.people_notified_at],
  ];
  // The regulator and families are told only where serious harm is likely; schools always are.
  const needed = done.filter(([s]) => s === "controllers_told" || b.serious_harm_likely);
  const ready = b.serious_harm_likely !== null && needed.every(([, at]) => at);
  return (
    <li className="flex flex-col gap-2 py-4">
      <h3 className="font-semibold text-heading">{t("staff.breachHead", { date: when(b.discovered_at, true), severity: t(`staff.severity.${b.severity}`) })}</h3>
      <p>{b.summary}</p>
      <p className={`text-sm ${urgent ? "text-danger" : "text-muted-foreground"}`}>
        {t(`staff.breachState.${b.status}`)}{b.status !== "closed" && <> · {t(urgent ? "staff.deadlinePassed" : "staff.deadline", { date: when(b.deadline, true) })}</>}
      </p>
      <ul className="text-sm">
        <li>{b.serious_harm_likely === null ? t("staff.notAssessed") : t(b.serious_harm_likely ? "staff.harmYes" : "staff.harmNo")}</li>
        {needed.map(([s, at]) => <li key={s}>{at ? t(`staff.done.${camel(s)}`, { date: when(at, true) }) : t(`staff.todo.${camel(s)}`)}</li>)}
      </ul>
      {b.status !== "closed" && b.serious_harm_likely === null && (
        <form onSubmit={(e) => { e.preventDefault(); void act(() => staffApi.assess(b.id, harm === "yes", why)); }} className="flex flex-col gap-3">
          <Select label={t("staff.harmLabel")} required value={harm} onChange={(e) => setHarm(e.target.value)}>
            <option value="">{t("staff.choose")}</option>
            <option value="yes">{t("staff.yes")}</option>
            <option value="no">{t("staff.no")}</option>
          </Select>
          <TextArea label={t("staff.harmWhy")} required minLength={10} maxLength={4000} value={why} onChange={(e) => setWhy(e.target.value)} />
          <Button type="submit" className="w-fit">{t("staff.saveAssessment")}</Button>
        </form>
      )}
      {b.status !== "closed" && (
        <div className="flex flex-wrap items-end gap-3">
          {needed.filter(([, at]) => !at).map(([s]) => (
            <span key={s} className="flex flex-wrap items-end gap-2">
              {s === "ncsa_notified" && <Field label={t("staff.ncsaReference")} dir="auto" maxLength={80} value={ref} onChange={(e) => setRef(e.target.value)} />}
              <Button variant="ghost" onClick={() => void act(() => staffApi.step(b.id, s, s === "ncsa_notified" ? ref || null : null))}>{t(`staff.mark.${camel(s)}`)}</Button>
            </span>
          ))}
          {b.status === "open" && <Button variant="ghost" onClick={() => void act(() => staffApi.step(b.id, "contained", null))}>{t("staff.mark.contained")}</Button>}
          {ready && <Button onClick={() => void act(() => staffApi.step(b.id, "closed", null))}>{t("staff.mark.closed")}</Button>}
        </div>
      )}
    </li>
  );
}

function NewBreach({ dir, act }: { dir: Directory; act: Act }) {
  const t = useT();
  const { say } = useCovers(dir);
  const blank = { at: "", summary: "", kinds: "", severity: "medium", people: "" };
  const [f, setF] = useState(blank);
  const [orgs, setOrgs] = useState<string[]>([]);
  const [key, setKey] = useState(formKey);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault();
    const ok = await act(() => staffApi.openBreach({
      discovered_at: `${f.at}:00+03:00`, summary: f.summary, data_categories: f.kinds, organisations: orgs, severity: f.severity, people_affected: f.people === "" ? null : Number(f.people),
    }, key));
    if (ok) { setF(blank); setOrgs([]); setKey(formKey()); }
  }
  return (
    <details className="mt-4 border-t border-border pt-3">
      <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold underline">{t("staff.newBreach")}</summary>
      <form onSubmit={submit} className="mt-2 grid gap-3 sm:grid-cols-2">
        <Field label={t("staff.foundAt")} hint={t("staff.foundAtHint")} type="datetime-local" required value={f.at} onChange={set("at")} />
        <Select label={t("staff.severityLabel")} value={f.severity} onChange={set("severity")}>
          {SEVERITY.map((s) => <option key={s} value={s}>{t(`staff.severity.${s}`)}</option>)}
        </Select>
        <div className="sm:col-span-2"><TextArea label={t("staff.what")} hint={t("staff.whatHint")} required minLength={10} maxLength={4000} value={f.summary} onChange={set("summary")} /></div>
        <Field label={t("staff.kinds")} hint={t("staff.kindsHint")} dir="auto" required maxLength={200} value={f.kinds} onChange={set("kinds")} />
        <Field label={t("staff.people")} type="number" min={0} value={f.people} onChange={set("people")} />
        <fieldset className="sm:col-span-2">
          <legend className="mb-1 text-sm font-medium text-heading">{t("staff.schoolsAffected")}</legend>
          <div className="grid max-h-60 gap-x-6 overflow-y-auto sm:grid-cols-2">
            {dir.schools.map((s) => (
              <label key={s.id} className="flex min-h-11 items-center gap-3">
                <input type="checkbox" className="size-5 shrink-0 accent-[var(--primary)]" checked={orgs.includes(s.id)} onChange={(e) => setOrgs(e.target.checked ? [...orgs, s.id] : orgs.filter((x) => x !== s.id))} />
                <span>{say(s)}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Button type="submit" className="w-fit">{t("staff.saveBreach")}</Button>
      </form>
    </details>
  );
}
