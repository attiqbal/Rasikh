"use client";

// The ministry's Student Protection and Care Policy for one school: who the protection officer is,
// the dates the school confirms, and the yearly report it can print or save. Leaders and admins
// name officers; leaders and the welfare team see the year. Counts only, never a pupil's name.

import { use, useMemo, useState } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Select, useWhen } from "@/components/ui/page";
import { useSaySupport } from "@/components/support/bits";
import { Contacts, OfficerList } from "@/components/support/protection";
import { useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { YEAR_DATES, protectionApi, type OfficerFields, type OfficerRow, type Officers, type Report, type YearDates } from "@/lib/protection";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function Protection({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, setData, error, reload } = useLoad(() => protectionApi.officers(org), [org]);
  const school = useLoad(() => schoolsApi.school(org), [org]).data;
  const seesYear = school?.my_roles.some((r) => r === "school_leader" || r === "welfare_team");
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-6 print:hidden">
      <PageHead title={t("protection.title")} intro={t("protection.intro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <ErrorNote message={error} />
      {data && (
        <Card>
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("protection.officersTitle")}</h2>
          {data.officers.length > 0 ? <OfficerList rows={data.officers} /> : <p className="font-semibold text-danger">{t("protection.noOfficer")}</p>}
          <h3 className="mb-1 mt-5 font-semibold text-heading">{t("protection.callTitle")}</h3>
          <Contacts rows={data.contacts} />
        </Card>
      )}
      {data?.can_manage && <Manage org={org} data={data} onData={setData} reload={reload} />}
      </div>
      {seesYear && <Year org={org} officers={JSON.stringify(data?.officers)} name={school?.name ?? ""} />}
    </div>
  );
}

const EMPTY = { name: "", phone: "", covers: "", accreditation: "", trained_on: "", ministry_told_on: "" };
type Form = typeof EMPTY;
const clean = (f: Form): OfficerFields => ({
  name: f.name, phone: f.phone || null, covers: f.covers || null, accreditation: f.accreditation || null,
  trained_on: f.trained_on || null, ministry_told_on: f.ministry_told_on || null,
});

function OfficerForm({ value, onChange }: { value: Form; onChange: (f: Form) => void }) {
  const t = useT();
  const set = (k: keyof Form) => (e: { target: { value: string } }) => onChange({ ...value, [k]: e.target.value });
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field label={t("protection.form.name")} hint={t("protection.form.nameHint")} maxLength={80} dir="auto" value={value.name} onChange={set("name")} />
      <Field label={t("protection.form.phone")} hint={t("protection.form.phoneHint")} type="tel" dir="ltr" maxLength={24} value={value.phone} onChange={set("phone")} />
      <Field label={t("protection.form.covers")} hint={t("protection.form.coversHint")} maxLength={120} dir="auto" value={value.covers} onChange={set("covers")} />
      <Field label={t("protection.form.accreditation")} maxLength={120} dir="auto" value={value.accreditation} onChange={set("accreditation")} />
      <Field label={t("protection.form.trainedOn")} type="date" value={value.trained_on} onChange={set("trained_on")} />
      <Field label={t("protection.form.ministryToldOn")} hint={t("protection.form.ministryToldHint")} type="date" value={value.ministry_told_on} onChange={set("ministry_told_on")} />
    </div>
  );
}

function Manage({ org, data, onData, reload }: { org: string; data: Officers; onData: (d: Officers) => void; reload: () => Promise<void> }) {
  const t = useT();
  const say = useSaySupport();
  const when = useWhen();
  const [open, setOpen] = useState<string | null>(null);
  const [form, setForm] = useState<Form>(EMPTY);
  const [person, setPerson] = useState("");
  const [kind, setKind] = useState("officer");
  const [error, setError] = useState<string | null>(null);
  const key = useMemo(() => newKey(`officer-${open}`), [open]);
  const now = (data.all ?? []).filter((o) => !o.ended_on);
  const past = (data.all ?? []).filter((o) => o.ended_on);
  const free = (data.team ?? []).filter((p) => !now.some((o) => o.person_id === p.person_id));
  const edit = (o: OfficerRow) => {
    setError(null); setOpen(open === o.officer_id ? null : o.officer_id);
    setForm({ name: o.name, phone: o.phone ?? "", covers: o.covers ?? "", accreditation: o.accreditation ?? "", trained_on: o.trained_on ?? "", ministry_told_on: o.ministry_told_on ?? "" });
  };
  async function run(action: () => Promise<Officers | unknown>) {
    setError(null);
    try {
      const r = await action();
      if (r && typeof r === "object" && "officers" in r) onData(r as Officers); else await reload();
      setOpen(null); setForm(EMPTY); setPerson("");
    } catch (e) { setError(say(e)); }
  }
  return (
    <Card>
      <h2 className="text-xl font-semibold text-heading">{t("protection.manageTitle")}</h2>
      <p className="mb-3 text-muted-foreground">{t("protection.manageIntro")}</p>
      <ul className="flex flex-col divide-y divide-border">
        {now.map((o) => (
          <li key={o.officer_id} className="flex flex-col gap-3 py-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span>
                <bdi className="font-semibold text-heading">{o.name}</bdi> · {t(`protection.kind.${o.kind}`)}
                <span className="block text-sm text-muted-foreground">{o.ministry_told_on ? t("protection.ministryTold", { date: when(o.ministry_told_on) }) : t("protection.ministryNotTold")}</span>
                {o.left_team && <span className="block text-sm font-semibold text-danger">{t("protection.leftTeam")}</span>}
              </span>
              <span className="flex flex-wrap gap-2">
                <Btn tone="outline" aria-expanded={open === o.officer_id} aria-label={`${t("protection.edit")}: ${o.name}`} onClick={() => edit(o)}>{t("protection.edit")}</Btn>
                <Btn tone="outline" aria-label={`${t("protection.end")}: ${o.name}`} onClick={() => run(() => protectionApi.end(o.officer_id))}>{t("protection.end")}</Btn>
              </span>
            </div>
            {open === o.officer_id && (
              <>
                <OfficerForm value={form} onChange={setForm} />
                <span><Btn disabled={!form.name.trim()} onClick={() => run(() => protectionApi.change(o.officer_id, clean(form)))}>{t("protection.save")}</Btn></span>
              </>
            )}
          </li>
        ))}
      </ul>
      {open === "new" ? (
        <div className="mt-3 flex flex-col gap-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label={t("protection.form.person")} hint={t("protection.form.personHint")} value={person} onChange={(e) => setPerson(e.target.value)}>
              <option value="">{t("b6.act.choosePerson")}</option>
              {free.map((p) => <option key={p.person_id} value={p.person_id}>{p.name}</option>)}
            </Select>
            <Select label={t("protection.form.kind")} value={kind} onChange={(e) => setKind(e.target.value)}>
              {["officer", "deputy"].map((k) => <option key={k} value={k}>{t(`protection.kind.${k}`)}</option>)}
            </Select>
          </div>
          <OfficerForm value={form} onChange={setForm} />
          <span className="flex flex-wrap gap-3">
            <Btn disabled={!person || !form.name.trim()} onClick={() => run(() => protectionApi.appoint(org, { ...clean(form), person_id: person, kind }, key))}>{t("protection.appoint")}</Btn>
            <Btn tone="outline" onClick={() => setOpen(null)}>{t("protection.cancel")}</Btn>
          </span>
        </div>
      ) : free.length > 0 ? (
        <Btn className="mt-3" tone={now.length ? "outline" : undefined} onClick={() => { setError(null); setForm(EMPTY); setKind(now.some((o) => o.kind === "officer") ? "deputy" : "officer"); setOpen("new"); }}>{t("protection.add")}</Btn>
      ) : <p className="mt-3 text-sm text-muted-foreground">{t("protection.noTeam")}</p>}
      <ErrorNote message={error} />
      {past.length > 0 && (
        <details className="mt-4">
          <summary className="min-h-11 cursor-pointer py-2 underline">{t("protection.past", { n: past.length })}</summary>
          <ul>{past.map((o) => <li key={o.officer_id}><bdi>{o.name}</bdi> · {t(`protection.kind.${o.kind}`)} · {t("protection.fromTo", { from: when(o.started_on), to: when(o.ended_on!) })}</li>)}</ul>
        </details>
      )}
    </Card>
  );
}

function years(now: Date): string[] {
  const y = now.getMonth() >= 7 ? now.getFullYear() : now.getFullYear() - 1;
  return [0, 1, 2].map((n) => `${y - n}-${y - n + 1}`);
}

function Year({ org, officers, name }: { org: string; officers: string; name: string }) {
  const t = useT();
  const options = useMemo(() => years(new Date()), []);
  const [year, setYear] = useState(options[0]);
  // Naming an officer changes the report, so it loads again.
  const { data, setData, error } = useLoad(() => protectionApi.report(org, year), [org, year, officers]);
  return (
    <>
      <div className="max-w-xs print:hidden">
        <Select label={t("protection.year")} value={year} onChange={(e) => setYear(e.target.value)}>
          {options.map((y) => <option key={y} value={y}>{y}</option>)}
        </Select>
      </div>
      <ErrorNote message={error} />
      {data && <div className="print:hidden"><DatesForm key={data.school_year} org={org} report={data} onSaved={setData} /></div>}
      {data && <ReportCard r={data} name={name} />}
    </>
  );
}

function DatesForm({ org, report, onSaved }: { org: string; report: Report; onSaved: (r: Report) => void }) {
  const t = useT();
  const say = useSaySupport();
  const [d, setD] = useState<YearDates>(report.dates);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  async function save() {
    try { onSaved(await protectionApi.saveYear(org, report.school_year, d)); setNote({ ok: true, text: t("protection.saved") }); }
    catch (e) { setNote({ ok: false, text: say(e) }); }
  }
  return (
    <Card>
      <h2 className="text-xl font-semibold text-heading">{t("protection.datesTitle")}</h2>
      <p className="mb-3 text-muted-foreground">{t("protection.datesIntro")}</p>
      <div className="grid items-end gap-4 sm:grid-cols-2">
        {YEAR_DATES.map((k) => <Field key={k} type="date" label={t(`protection.date.${camel(k)}`)} value={d[k] ?? ""} onChange={(e) => setD({ ...d, [k]: e.target.value || null })} />)}
        <Field type="number" min={0} max={5000} label={t("protection.date.staffTrained")} value={d.staff_trained ?? ""} onChange={(e) => setD({ ...d, staff_trained: e.target.value === "" ? null : Number(e.target.value) })} />
      </div>
      <span className="mt-4 flex flex-wrap items-center gap-3">
        <Btn onClick={save}>{t("protection.save")}</Btn>
        {note?.ok && <span role="status">{note.text}</span>}
      </span>
      <ErrorNote message={note && !note.ok ? note.text : null} />
    </Card>
  );
}

function ReportCard({ r, name }: { r: Report; name: string }) {
  const t = useT();
  const when = useWhen();
  const c = r.concerns;
  const figures: [string, string | number][] = [
    [t("protection.n.total"), c.total], [t("protection.n.open"), c.open], [t("protection.n.askedByPupils"), c.asked_by_pupils],
    [t("protection.n.readLate"), c.read_late], [t("protection.n.median"), c.median_hours_to_read ?? "-"],
    [t("protection.n.immediate"), c.immediate], [t("protection.n.immediateReported"), c.immediate_reported],
    [t("protection.n.allegations"), c.allegations], [t("protection.n.allegationsInvestigated"), c.allegations_investigated],
  ];
  const groups: [string, string, Record<string, number>][] = [
    [t("protection.by.category"), "b6.category", c.by_category], [t("protection.by.agency"), "protection.agency", c.by_agency],
    [t("protection.by.outcome"), "b6.outcome", c.by_outcome],
  ];
  const duty = (d: Report["duties"][number]) => `${t(`protection.state.${d.state}`)}${d.on ? ` · ${when(d.on)}` : ""}`;
  function csv() {
    const rows = [
      [t("protection.reportTitle"), r.school_year], [t("protection.school"), name], ["", ""],
      ...r.officers.map((o) => [t(`protection.kind.${o.kind}`), o.name]), ["", ""],
      ...r.duties.map((d) => [t(`protection.duty.${camel(d.key)}`), duty(d)]), ["", ""], ...figures,
      ...groups.flatMap(([title, base, v]) => [["", ""], [title, ""], ...Object.entries(v).map(([k, n]) => [t(`${base}.${camel(k)}`), n])]),
    ];
    // A name typed by a person must not run as a formula when a spreadsheet opens the file.
    const cell = (x: unknown) => `"${String(x).replace(/^([=+\-@])(?=.)/, "'$1").replace(/"/g, '""')}"`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\ufeff" + rows.map((x) => x.map(cell).join(",")).join("\r\n")], { type: "text/csv" }));
    a.download = `student-protection-${r.school_year}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <section aria-labelledby="report" className="flex flex-col gap-4 rounded-lg bg-card p-5">
      <div>
        <h2 id="report" className="text-xl font-semibold text-heading">{t("protection.reportTitle")} <bdi>{r.school_year}</bdi></h2>
        <p className="text-muted-foreground"><bdi>{name}</bdi> · {t("protection.madeOn", { date: when(r.made_at) })}</p>
      </div>
      <div className="flex flex-wrap gap-3 print:hidden">
        <Btn onClick={() => window.print()}>{t("protection.print")}</Btn>
        <Btn tone="outline" onClick={csv}>{t("protection.csv")}</Btn>
      </div>
      <p className="text-sm text-muted-foreground">{t("protection.reportNote")}</p>
      {r.officers.length > 0 && (
        <div>
          <h3 className="font-semibold text-heading">{t("protection.officersTitle")}</h3>
          <ul>{r.officers.map((o, i) => <li key={i}><bdi>{o.name}</bdi> · {t(`protection.kind.${o.kind}`)} · {o.ended_on ? t("protection.fromTo", { from: when(o.started_on), to: when(o.ended_on) }) : t("protection.since", { date: when(o.started_on) })}</li>)}</ul>
        </div>
      )}
      <div>
        <h3 className="font-semibold text-heading">{t("protection.dutiesTitle")}</h3>
        <dl className="divide-y divide-border">
          {r.duties.map((d) => (
            <div key={d.key} className="flex flex-wrap justify-between gap-x-4 py-2">
              <dt>{t(`protection.duty.${camel(d.key)}`)}</dt>
              <dd className={d.state === "missing" ? "font-semibold text-danger" : "text-heading"}>{duty(d)}</dd>
            </div>
          ))}
        </dl>
      </div>
      <div>
        <h3 className="font-semibold text-heading">{t("protection.figuresTitle")}</h3>
        <dl className="divide-y divide-border">
          {figures.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2"><dt>{k}</dt><dd className="text-heading">{v}</dd></div>)}
        </dl>
      </div>
      <div className="grid gap-5 sm:grid-cols-3">
        {groups.map(([title, base, v]) => (
          <div key={base}>
            <h3 className="font-semibold text-heading">{title}</h3>
            {Object.keys(v).length === 0 ? <p className="text-muted-foreground">{t("protection.noneYet")}</p> : (
              <dl>{Object.entries(v).sort((a, b) => b[1] - a[1]).map(([k, n]) => <div key={k} className="flex justify-between gap-3 py-1"><dt>{t(`${base}.${camel(k)}`)}</dt><dd>{n}</dd></div>)}</dl>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
