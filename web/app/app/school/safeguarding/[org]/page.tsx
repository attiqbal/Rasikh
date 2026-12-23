"use client";

// Safeguarding (Rasikh 2031, B6). Any member of staff records a worry here in under a minute and
// then sees only that it was received. The welfare team sees the queue: immediate danger first,
// then overdue, then by due time. Leaders see counts. Nothing here leaves the school or reaches
// an AI.

import { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Segmented, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { ApiError, newKey } from "@/lib/api";
import { schoolsApi, type SchoolClass } from "@/lib/schools";
import { Contacts, OfficerList } from "@/components/support/protection";
import { Select } from "@/components/ui/page";
import { protectionApi, type Officers } from "@/lib/protection";
import { schoolPupils } from "@/lib/support";
import { CATEGORIES, URGENCIES, key, safeguardingApi, type Category, type Counts, type Mine, type Row, type Urgency } from "@/lib/safeguarding";

type Room = { id: string; name: string; pupils: { id: string; display_name: string }[] };

function RaiseForm({ org, who, onDone }: { org: string; who: Officers | null; onDone: () => void }) {
  const t = useT();
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [klass, setKlass] = useState<Room | null>(null);
  // The welfare team and leaders may teach no class: they choose from the whole school.
  const [rooms, setRooms] = useState<Room[]>([]);
  const [picked, setPicked] = useState<string[]>([]);
  const [category, setCategory] = useState<Category>("distress");
  const [urgency, setUrgency] = useState<Urgency>("routine");
  const [staff, setStaff] = useState<{ person_id: string; name: string }[]>([]);
  const [about, setAbout] = useState("");
  const [summary, setSummary] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<Mine | null>(null);
  const formKey = useMemo(() => newKey("concern"), []);
  useEffect(() => {
    schoolPupils(org).then((all) => setRooms([...new Set(all.map((p) => p.class))].map((name) => ({
      id: name, name, pupils: all.filter((p) => p.class === name).map((p) => ({ id: p.pupil_id, display_name: p.name })),
    }))), () => schoolsApi.classes(org).then((r) => setClasses(r.classes), () => setClasses([])));
  }, [org]);
  const choose = (id: string) => {
    setPicked([]);
    const room = rooms.find((r) => r.id === id);
    if (room || !id) setKlass(room ?? null);
    else schoolsApi.klass(id).then(setKlass, () => setError(t("rasikh.loadFailed")));
  };

  const adult = category === "staff_allegation";
  useEffect(() => { if (adult) safeguardingApi.staff(org).then(setStaff, () => setStaff([])); }, [adult, org]);

  const danger = urgency === "immediate" && (
    <div role="alert" className="mt-3 rounded-md border border-danger p-4">
      <p className="font-semibold text-danger">{t("b6.raise.immediateNote")}</p>
      {who && <Contacts rows={who.contacts} />}
    </div>
  );
  if (sent) return <Surface className="p-5">{sent.told === false
    ? <div role="alert"><p className="font-semibold text-danger">{t("b6.raise.unread")}</p>{who && <Contacts rows={who.contacts} />}</div>
    : <><p role="status" className="text-heading">{t("b6.raise.received")}</p>{danger}</>}</Surface>;
  const submit = async () => {
    setError(null);
    try {
      setSent(await safeguardingApi.raise(org, { pupil_ids: picked, category, urgency, summary, ...(adult && about ? { about_person: about } : {}) }, formKey));
      onDone();
    } catch (e) {
      setError(e instanceof ApiError && e.status === 422 ? t("b6.raise.checkForm") : t("rasikh.saveFailed"));
    }
  };
  return (
    <Surface className="p-5">
      <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.raise.title")}</h2>
      <p className="mb-4 text-sm text-muted-foreground">{t("b6.raise.intro")}</p>
      <div className="flex flex-col gap-4">
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.class")}</span>
          <select className="min-h-12 w-full rounded-sm border border-border bg-background px-3" value={klass?.id ?? ""}
            onChange={(e) => choose(e.target.value)}>
            <option value="">{t("b6.raise.chooseClass")}</option>
            {(rooms.length > 0 ? rooms : classes).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </label>
        {klass && (
          <fieldset>
            <legend className="mb-1.5 text-sm font-medium text-heading">{t("b6.raise.pupils")}</legend>
            <div className="flex flex-wrap gap-3">
              {klass.pupils.map((p) => (
                <label key={p.id} className="flex min-h-11 items-center gap-2">
                  <input type="checkbox" checked={picked.includes(p.id)}
                    onChange={(e) => setPicked(e.target.checked ? [...picked, p.id] : picked.filter((x) => x !== p.id))} />
                  {p.display_name}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.category")}</span>
          <select className="min-h-12 w-full rounded-sm border border-border bg-background px-3" value={category}
            onChange={(e) => setCategory(e.target.value as Category)}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{t(`b6.category.${key(c)}`)}</option>)}
          </select>
        </label>
        {adult && (
          <Select label={t("b6.raise.aboutPerson")} hint={t("b6.raise.aboutPersonHint")} value={about} onChange={(e) => setAbout(e.target.value)}>
            <option value="">{t("b6.raise.aboutOther")}</option>
            {staff.map((s) => <option key={s.person_id} value={s.person_id}>{s.name}</option>)}
          </Select>
        )}
        <div>
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.urgency")}</span>
          <Segmented label={t("b6.raise.urgency")} value={urgency} onChange={setUrgency}
            options={URGENCIES.map((u) => ({ value: u, label: t(`b6.urgency.${key(u)}`) }))} />
          {danger}
        </div>
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.summary")}</span>
          <textarea className="min-h-32 w-full rounded-md border border-border bg-background p-3" value={summary}
            minLength={10} maxLength={4000} onChange={(e) => setSummary(e.target.value)} />
          <span className="mt-1 block text-sm text-muted-foreground">{t("b6.raise.summaryHint")}</span>
        </label>
        <ErrorNote message={error} />
        <Btn disabled={picked.length === 0 || summary.trim().length < 10} onClick={submit}>{t("b6.raise.send")}</Btn>
      </div>
    </Surface>
  );
}

export default function Safeguarding({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b6.title"));
  const [rows, setRows] = useState<Row[] | null>(null);
  const [counts, setCounts] = useState<Counts | null>(null);
  const [mine, setMine] = useState<Mine[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [who, setWho] = useState<Officers | null>(null);
  useEffect(() => { protectionApi.officers(org).then(setWho, () => setWho(null)); }, [org]);
  const load = () => {
    safeguardingApi.mine(org).then(setMine, () => setMine([]));
    safeguardingApi.queue(org).then((q) => { setRows(q.concerns); setCounts(q.counts); }, () => {
      setRows(null);
      safeguardingApi.summary(org).then((s) => setCounts(s.counts), (e) => {
        if (!(e instanceof ApiError && e.status === 404)) setError(t("rasikh.loadFailed"));
      });
    });
  };
  useEffect(load, [org]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b6.title")}</h1>
      <Note>{t("b6.intro")}</Note>
      <ErrorNote message={error} />
      {who && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("protection.officersTitle")}</h2>
          {who.officers.length > 0 ? <OfficerList rows={who.officers} /> : <p className="font-semibold text-danger">{t("protection.noOfficer")}</p>}
          <Link href={`/app/school/protection/${org}`} className="inline-flex min-h-11 items-center underline">{t("protection.title")}</Link>
        </Surface>
      )}
      <RaiseForm org={org} who={who} onDone={load} />
      {counts && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.queue.counts")}</h2>
          <p>{t("b6.queue.countLine", { open: counts.open, overdue: counts.overdue, immediate: counts.immediate })}</p>
        </Surface>
      )}
      {rows && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.queue.title")}</h2>
          {rows.length === 0 ? <p className="text-muted-foreground">{t("b6.queue.empty")}</p> : (
            <ul className="flex flex-col gap-2">
              {rows.map((r) => (
                <li key={r.concern_id} className="border-b border-border pb-2">
                  <Link href={`/app/school/safeguarding/case/${r.concern_id}`} className="font-semibold text-heading underline">
                    {r.pupils.map((p) => p.name).join("، ")}
                  </Link>{" "}
                  <span className="text-sm text-muted-foreground">
                    {t(`b6.category.${key(r.category)}`)} · {t(`b6.urgency.${key(r.urgency)}`)} · {t(`b6.status.${key(r.status)}`)} · {t(`b6.source.${key(r.source)}`)} · {day(r.raised_at, locale)}
                  </span>
                  {r.overdue && <span className="ms-2 text-sm font-semibold text-danger">{t("b6.queue.overdue")}</span>}
                </li>
              ))}
            </ul>
          )}
        </Surface>
      )}
      {mine.length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.mine.title")}</h2>
          <ul className="flex flex-col gap-1">
            {mine.map((m) => (
              <li key={m.concern_id}>{day(m.raised_at, locale)} · {m.state ? t(`b6.mine.${key(m.state)}`) : t("b6.mine.received")}</li>
            ))}
          </ul>
        </Surface>
      )}
    </div>
  );
}
