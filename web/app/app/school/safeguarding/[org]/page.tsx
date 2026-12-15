"use client";

// Safeguarding (Rasikh 2031, B6). Any member of staff records a worry here in under a minute and
// then sees only that it was received. The welfare team sees the queue: immediate danger first,
// then overdue, then by due time. Leaders see counts. Nothing here leaves the school or reaches
// an AI. Thin on purpose until B12's design system lands.

import { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { ApiError, newKey } from "@/lib/api";
import { schoolsApi, type ClassDetail, type SchoolClass } from "@/lib/schools";
import { CATEGORIES, URGENCIES, key, safeguardingApi, type Category, type Counts, type Mine, type Row, type Urgency } from "@/lib/safeguarding";

function RaiseForm({ org, onDone }: { org: string; onDone: () => void }) {
  const t = useT();
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [picked, setPicked] = useState<string[]>([]);
  const [category, setCategory] = useState<Category>("distress");
  const [urgency, setUrgency] = useState<Urgency>("routine");
  const [summary, setSummary] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const formKey = useMemo(() => newKey("concern"), []);
  useEffect(() => { schoolsApi.classes(org).then((r) => setClasses(r.classes), () => setClasses([])); }, [org]);

  if (sent) return <Card><p role="status" className="text-heading">{t("b6.raise.received")}</p></Card>;
  const submit = async () => {
    setError(null);
    try {
      await safeguardingApi.raise(org, { pupil_ids: picked, category, urgency, summary }, formKey);
      setSent(true);
      onDone();
    } catch (e) {
      setError(e instanceof ApiError && e.status === 422 ? t("b6.raise.checkForm") : t("rasikh.saveFailed"));
    }
  };
  return (
    <Card>
      <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.raise.title")}</h2>
      <p className="mb-4 text-sm text-muted-foreground">{t("b6.raise.intro")}</p>
      <div className="flex flex-col gap-4">
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.class")}</span>
          <select className="min-h-12 w-full rounded-sm border border-border bg-background px-3" value={klass?.id ?? ""}
            onChange={(e) => { setPicked([]); if (e.target.value) schoolsApi.klass(e.target.value).then(setKlass); }}>
            <option value="">{t("b6.raise.chooseClass")}</option>
            {classes.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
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
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium text-heading">{t("b6.raise.urgency")}</legend>
          <div className="flex flex-wrap gap-4">
            {URGENCIES.map((u) => (
              <label key={u} className="flex min-h-11 items-center gap-2">
                <input type="radio" name="urgency" checked={urgency === u} onChange={() => setUrgency(u)} />
                {t(`b6.urgency.${key(u)}`)}
              </label>
            ))}
          </div>
          {urgency === "immediate" && <p className="mt-2 text-sm font-semibold text-danger">{t("b6.raise.immediateNote")}</p>}
        </fieldset>
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.raise.summary")}</span>
          <textarea className="min-h-32 w-full rounded-sm border border-border bg-background p-3" value={summary}
            minLength={10} maxLength={4000} onChange={(e) => setSummary(e.target.value)} />
          <span className="mt-1 block text-sm text-muted-foreground">{t("b6.raise.summaryHint")}</span>
        </label>
        <ErrorNote message={error} />
        <Button disabled={picked.length === 0 || summary.trim().length < 10} onClick={submit}>{t("b6.raise.send")}</Button>
      </div>
    </Card>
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
      <RaiseForm org={org} onDone={load} />
      {counts && (
        <Card>
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.queue.counts")}</h2>
          <p>{t("b6.queue.countLine", { open: counts.open, overdue: counts.overdue, immediate: counts.immediate })}</p>
        </Card>
      )}
      {rows && (
        <Card>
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
        </Card>
      )}
      {mine.length > 0 && (
        <Card>
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.mine.title")}</h2>
          <ul className="flex flex-col gap-1">
            {mine.map((m) => (
              <li key={m.concern_id}>{day(m.raised_at, locale)} · {m.state ? t(`b6.mine.${key(m.state)}`) : t("b6.mine.received")}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
