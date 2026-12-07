"use client";

// Policy settings and the school-year calendar for one place (Rasikh WS3). Every setting shows
// where its value comes from and whether a higher level has locked it; only what this level may
// change is editable. The server checks every change and keeps an audit trail.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Lock } from "lucide-react";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { schoolYear, schoolsApi, type CalendarOut, type Setting } from "@/lib/schools";

type Params = { level: string; id: string };

export default function SettingsPage({ params }: { params: Promise<Params> }) {
  const { level, id } = use(params);
  const t = useT();
  useTabTitle(t("school.settingsTitle"));
  const [settings, setSettings] = useState<Setting[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try { setSettings((await schoolsApi.settings(level, id)).settings); }
    catch (e) { setError(e instanceof ApiError && e.status === 404 ? t("school.notYours") : t("school.loadFailed")); }
  }, [level, id, t]);
  useEffect(() => { void load(); }, [load]);

  async function save(key: string, value: unknown) {
    setError(null);
    try { await schoolsApi.setSetting(level, id, key, value === null ? {} : { value }); await load(); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); }
  }

  return (
    <div className="flex flex-col gap-6">
      <Link href={level === "class" ? `/app/school/class/${id}` : "/app/school"} className="w-fit text-sm underline">{t("school.back")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("school.settingsTitle")}</h1>
      <p className="text-muted-foreground">{t("school.settingsIntro")}</p>
      <ErrorNote message={error} />
      {settings && (
        <Card>
          <ul className="flex flex-col divide-y divide-border">
            {settings.map((s) => <SettingRow key={s.key} s={s} onSave={save} />)}
          </ul>
        </Card>
      )}
      {level !== "class" && <CalendarPanel level={level} id={id} />}
    </div>
  );
}

function SettingRow({ s, onSave }: { s: Setting; onSave: (key: string, value: unknown) => Promise<void> }) {
  const t = useT();
  const [draft, setDraft] = useState(String(s.value));
  useEffect(() => setDraft(String(s.value)), [s.value]);
  const editable = s.this_level_may_set;
  const parsed = s.type === "int" ? Number(draft) : s.type === "bool" ? draft === "true" : draft;
  return (
    <li className="flex flex-col gap-2 py-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span dir="ltr" className="font-mono text-sm text-heading">{s.key}</span>
        <span className="text-xs text-muted-foreground">
          {t("school.from", { level: t(`school.level.${s.source}`) })}
          {s.locked_at && (
            <span className="ms-2 inline-flex items-center gap-1"><Lock aria-hidden className="size-3" />{t("school.lockedAt", { level: t(`school.level.${s.locked_at}`) })}</span>
          )}
        </span>
      </div>
      <p className="text-sm text-muted-foreground">{s.description}</p>
      <div className="flex flex-wrap items-center gap-3">
        {s.type === "bool" || s.choices ? (
          <select disabled={!editable} value={draft} onChange={(e) => setDraft(e.target.value)} className="min-h-11 rounded-sm border border-border bg-background px-3" aria-label={s.key}>
            {(s.type === "bool" ? [true, false] : s.choices ?? []).map((c) => (
              <option key={String(c)} value={String(c)}>{s.type === "bool" ? (c ? t("school.on") : t("school.off")) : String(c)}</option>
            ))}
          </select>
        ) : (
          <input disabled={!editable} type={s.type === "int" ? "number" : "text"} min={s.minimum ?? undefined} max={s.maximum ?? undefined}
            value={draft} onChange={(e) => setDraft(e.target.value)} aria-label={s.key}
            className="min-h-11 w-28 rounded-sm border border-border bg-background px-3" />
        )}
        {s.minimum !== null && s.maximum !== null && <span className="text-xs text-muted-foreground">{t("school.range", { min: s.minimum, max: s.maximum })}</span>}
        {editable && (
          <>
            <Button variant="accent" disabled={String(parsed) === String(s.value)} onClick={() => onSave(s.key, parsed)}>{t("school.save")}</Button>
            {s.set_here && <button type="button" className="min-h-11 text-sm underline" onClick={() => onSave(s.key, null)}>{t("school.useInherited")}</button>}
          </>
        )}
      </div>
    </li>
  );
}

type Row = { name: string; name_ar: string; starts_on: string; ends_on: string };
const blank = (n: number): Row[] => Array.from({ length: n }, () => ({ name: "", name_ar: "", starts_on: "", ends_on: "" }));
const COUNTS: Record<string, number> = { two_semesters: 2, three_terms: 3 };

function CalendarPanel({ level, id }: { level: string; id: string }) {
  const t = useT();
  const locale = useLocale();
  const year = schoolYear();
  const [cal, setCal] = useState<CalendarOut | null>(null);
  const [structure, setStructure] = useState("two_semesters");
  const [rows, setRows] = useState<Row[]>(blank(2));
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const load = useCallback(async () => {
    try { setCal(await schoolsApi.calendar(level, id, year)); } catch { setError(t("school.loadFailed")); }
  }, [level, id, year, t]);
  useEffect(() => { void load(); }, [load]);

  function pick(s: string) {
    setStructure(s);
    setRows((r) => (COUNTS[s] ? [...r, ...blank(6)].slice(0, COUNTS[s]) : r));
  }
  async function save() {
    setError(null);
    try {
      await schoolsApi.setCalendar(level, id, year, { structure, locked: false, terms: rows.map((r) => ({ ...r, name_ar: r.name_ar || null })) });
      setEditing(false);
      await load();
    } catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); }
  }
  const c = cal?.calendar;
  const lockedAbove = c?.locked_at && c.locked_at !== level;
  return (
    <Card>
      <h2 className="mb-1 font-semibold text-heading">{t("school.calendarTitle", { year })}</h2>
      {c ? (
        <>
          <p className="mb-3 text-sm text-muted-foreground">
            {t(`school.structure.${camel(c.structure)}`)} · {t("school.from", { level: t(`school.level.${camel(c.source)}`) })}
            {c.locked_at && <> · {t("school.lockedAt", { level: t(`school.level.${c.locked_at}`) })}</>}
          </p>
          <ol className="flex flex-col gap-1">
            {c.terms.map((term) => (
              <li key={term.seq} className="flex flex-wrap justify-between gap-2">
                <span>{locale === "ar" && term.name_ar ? term.name_ar : term.name}</span>
                <span dir="ltr" className="text-sm text-muted-foreground">{term.starts_on} – {term.ends_on}</span>
              </li>
            ))}
          </ol>
        </>
      ) : (
        <p className="text-muted-foreground">{t("school.noCalendar")}</p>
      )}
      {!lockedAbove && !editing && <Button variant="ghost" className="mt-4" onClick={() => setEditing(true)}>{t("school.setCalendar")}</Button>}
      {editing && (
        <div className="mt-5 flex flex-col gap-3 border-t border-border pt-5">
          <select value={structure} onChange={(e) => pick(e.target.value)} aria-label={t("school.calendarStructure")} className="min-h-11 w-fit rounded-sm border border-border bg-background px-3">
            {["two_semesters", "three_terms", "custom"].map((s) => <option key={s} value={s}>{t(`school.structure.${camel(s)}`)}</option>)}
          </select>
          {rows.map((r, i) => (
            <div key={i} className="grid grid-cols-2 gap-2 md:grid-cols-4">
              {(["name", "name_ar"] as const).map((f) => (
                <input key={f} aria-label={t(`school.term.${camel(f)}`)} placeholder={t(`school.term.${camel(f)}`)} value={r[f]} dir={f === "name_ar" ? "rtl" : "ltr"}
                  onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, [f]: e.target.value } : x)))}
                  className="min-h-11 rounded-sm border border-border bg-background px-3" />
              ))}
              {(["starts_on", "ends_on"] as const).map((f) => (
                <input key={f} type="date" aria-label={t(`school.term.${camel(f)}`)} value={r[f]}
                  onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, [f]: e.target.value } : x)))}
                  className="min-h-11 rounded-sm border border-border bg-background px-3" />
              ))}
            </div>
          ))}
          {structure === "custom" && rows.length < 6 && (
            <button type="button" className="min-h-11 w-fit text-sm underline" onClick={() => setRows([...rows, ...blank(1)])}>{t("school.addPeriod")}</button>
          )}
          <div className="flex gap-3">
            <Button onClick={save}>{t("school.save")}</Button>
            <Button variant="ghost" onClick={() => setEditing(false)}>{t("school.cancel")}</Button>
          </div>
        </div>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}
