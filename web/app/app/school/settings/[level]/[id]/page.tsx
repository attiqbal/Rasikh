"use client";

// Policy settings and the school-year calendar for one place (Rasikh WS3). Settings are grouped,
// named and explained in both languages; each shows where its value comes from, whether a higher
// level has locked it, and who changed it and why. An authority can lock a value for everyone
// below it. Only what this level may change is editable; the server checks every change.

import { use, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Lock } from "lucide-react";
import { Button, Card, ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Tick, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { schoolYear, schoolsApi, type CalendarOut, type Setting, type SettingBody, type SettingChange } from "@/lib/schools";

type Params = { level: string; id: string };

const plain = (s: string) => s.toLocaleLowerCase().normalize("NFKD").replace(/[\u0300-\u036f\u064b-\u065f]/g, "");

export default function SettingsPage({ params }: { params: Promise<Params> }) {
  const { level, id } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("school.settingsTitle"));
  const [settings, setSettings] = useState<Setting[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [find, setFind] = useState("");
  const [mine, setMine] = useState(false);
  const load = useCallback(async () => {
    try { setSettings((await schoolsApi.settings(level, id)).settings); }
    catch (e) { setError(e instanceof ApiError && e.status === 404 ? t("school.notYours") : t("school.loadFailed")); }
  }, [level, id, t]);
  useEffect(() => { void load(); }, [load]);

  async function save(key: string, body: SettingBody) {
    setError(null);
    try { await schoolsApi.setSetting(level, id, key, body); await load(); return true; }
    catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); return false; }
  }

  const groups = useMemo(() => {
    const q = plain(find.trim());
    const out = new Map<string, { title: string; rows: Setting[] }>();
    for (const s of settings ?? []) {
      if (mine && !s.this_level_may_set) continue;
      const text = plain([s.name, s.name_ar, s.description, s.description_ar ?? "", s.key].join(" "));
      if (q && !text.includes(q)) continue;
      const title = locale === "ar" ? s.group.name_ar : s.group.name;
      const g = out.get(s.group.key) ?? { title, rows: [] };
      g.rows.push(s);
      out.set(s.group.key, g);
    }
    return [...out.entries()].sort((a, b) => a[1].title.localeCompare(b[1].title, locale));
  }, [settings, find, mine, locale]);
  const searching = find.trim() !== "";

  return (
    <div className="flex flex-col gap-6">
      <Link href={level === "class" ? `/app/school/class/${id}` : "/app/school"} className="inline-flex min-h-11 w-fit items-center text-sm underline">{t("school.back")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("school.settingsTitle")}</h1>
      <p className="max-w-2xl text-muted-foreground">{t("school.settingsIntro")}</p>
      <ErrorNote message={error} />
      {!settings && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {settings && (
        <>
          <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
            <div className="min-w-64 flex-1"><Field label={t("settingsPage.find")} type="search" value={find} onChange={(e) => setFind(e.target.value)} /></div>
            <Tick label={t("settingsPage.onlyMine")} checked={mine} onChange={setMine} />
          </div>
          {groups.length === 0 && <p role="status" className="text-muted-foreground">{t("settingsPage.none")}</p>}
          <div className="flex flex-col gap-3">
            {groups.map(([key, g]) => (
              // Remounted when a search starts or ends, so results show without opening each group.
              <details key={`${key}-${searching}`} open={searching} className="rounded-lg bg-card">
                <summary className="flex min-h-14 cursor-pointer items-center justify-between gap-3 px-5 font-semibold text-heading">
                  <span>{g.title}</span>
                  <span className="text-sm font-normal text-muted-foreground">{t("settingsPage.count", { count: g.rows.length })}</span>
                </summary>
                <ul className="flex flex-col divide-y divide-border px-5 pb-3">
                  {g.rows.map((s) => <SettingRow key={s.key} s={s} level={level} scope={id} onSave={save} />)}
                </ul>
              </details>
            ))}
          </div>
        </>
      )}
      {level !== "class" && <CalendarPanel level={level} id={id} />}
    </div>
  );
}

function SettingRow({ s, level, scope, onSave }: { s: Setting; level: string; scope: string; onSave: (key: string, body: SettingBody) => Promise<boolean> }) {
  const t = useT();
  const locale = useLocale();
  const [draft, setDraft] = useState(String(s.value));
  const [lock, setLock] = useState(!!s.set_here?.locked);
  const [reason, setReason] = useState("");
  const [saved, setSaved] = useState(false);
  useEffect(() => { setDraft(String(s.value)); setLock(!!s.set_here?.locked); }, [s.value, s.set_here?.locked]);
  const name = locale === "ar" ? s.name_ar : s.name;
  const words = useSettingWords(s);
  const editable = s.this_level_may_set;
  const canLock = level === "nation" || level === "region";
  const parsed = s.type === "int" ? Number(draft) : s.type === "bool" ? draft === "true" : draft;
  const dirty = String(parsed) !== String(s.value) || lock !== !!s.set_here?.locked;
  async function save() {
    setSaved(false);
    // Whatever this level has already narrowed for those below it is sent back unchanged.
    const h = s.set_here;
    if (await onSave(s.key, { value: parsed, locked: lock, minimum: h?.minimum ?? null, maximum: h?.maximum ?? null, choices: h?.choices ?? null, reason: reason.trim() || null })) {
      setReason("");
      setSaved(true);
    }
  }
  return (
    <li className="flex flex-col gap-2 py-4" id={s.key}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-medium text-heading">{name}</h3>
        <span className="text-sm text-muted-foreground">
          {t("school.from", { level: t(`school.level.${s.source}`) })}
          {s.locked_at && (
            <span className="ms-2 inline-flex items-center gap-1"><Lock aria-hidden className="size-3" />{t("school.lockedAt", { level: t(`school.level.${s.locked_at}`) })}</span>
          )}
        </span>
      </div>
      <p className="max-w-3xl text-sm text-muted-foreground">{locale === "ar" && s.description_ar ? s.description_ar : s.description}</p>
      {s.locally_configured && <p className="text-sm text-warning">{t("settingsPage.local")}</p>}
      {editable ? (
        <>
          <div className="flex flex-wrap items-center gap-3">
            {s.type === "bool" || s.choices ? (
              <select value={draft} onChange={(e) => setDraft(e.target.value)} className="min-h-11 max-w-full rounded-sm border border-border bg-background px-3" aria-label={name}>
                {(s.type === "bool" ? [true, false] : s.choices ?? []).map((c) => <option key={String(c)} value={String(c)}>{words(c)}</option>)}
              </select>
            ) : (
              <input type={s.type === "int" ? "number" : "text"} min={s.minimum ?? undefined} max={s.maximum ?? undefined} dir={s.type === "str" ? "ltr" : undefined}
                value={draft} onChange={(e) => setDraft(e.target.value)} aria-label={name}
                className={`min-h-11 rounded-sm border border-border bg-background px-3 ${s.type === "str" ? "w-64 max-w-full" : "w-28"}`} />
            )}
            {s.minimum !== null && s.maximum !== null && <span className="text-sm text-muted-foreground">{t("school.range", { min: s.minimum, max: s.maximum })}</span>}
            {canLock && <Tick label={t("settingsPage.lock")} checked={lock} onChange={setLock} />}
          </div>
          {dirty && (
            <div className="flex flex-wrap items-end gap-3">
              <div className="min-w-56 flex-1"><Field label={t("settingsPage.reason")} value={reason} maxLength={300} onChange={(e) => setReason(e.target.value)} /></div>
              <Button variant="accent" onClick={save}>{t("school.save")}</Button>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-x-5">
            {s.set_here && <button type="button" className="min-h-11 text-sm underline" onClick={() => onSave(s.key, {})}>{t("school.useInherited")}</button>}
            <History s={s} level={level} scope={scope} />
            <span role="status" className="text-sm">{saved && !dirty ? t("settingsPage.saved") : ""}</span>
          </div>
        </>
      ) : (
        <p><strong className="font-semibold text-heading">{words(s.value)}</strong></p>
      )}
    </li>
  );
}

/** A value in words: on or off, the choice's own name, or the number. */
function useSettingWords(s: Setting) {
  const t = useT();
  const locale = useLocale();
  return (v: unknown) => {
    if (typeof v === "boolean") return v ? t("school.on") : t("school.off");
    const label = s.choice_labels[String(v)];
    return label ? (locale === "ar" ? label.name_ar : label.name) : String(v);
  };
}

function History({ s, level, scope }: { s: Setting; level: string; scope: string }) {
  const t = useT();
  const when = useWhen();
  const words = useSettingWords(s);
  const [rows, setRows] = useState<SettingChange[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => setRows(null), [s]); // a new change makes the open list out of date
  async function show() {
    try { setRows((await schoolsApi.settingHistory(level, scope, s.key)).history.reverse()); setError(null); }
    catch { setError(t("school.loadFailed")); }
  }
  const say = (r: SettingChange["old"]) => (!r || r.value === null ? t("settingsPage.inherited") : words(r.value) + (r.locked ? ` (${t("settingsPage.locked")})` : ""));
  return (
    <>
      <button type="button" aria-expanded={!!rows} className="min-h-11 text-sm underline" onClick={() => (rows ? setRows(null) : void show())}>
        {rows ? t("settingsPage.hideHistory") : t("settingsPage.history")}
      </button>
      {error && <span role="alert" className="text-sm text-danger">{error}</span>}
      {rows && (
        <ol className="order-last flex w-full flex-col gap-2 text-sm">
          {rows.length === 0 && <li className="text-muted-foreground">{t("settingsPage.noHistory")}</li>}
          {rows.map((c, i) => (
            <li key={i}>
              {t("settingsPage.change", { from: say(c.old), to: say(c.new) })}
              <span className="block text-muted-foreground">{when(c.at, true)}{c.by && <> · <bdi dir="ltr">{c.by}</bdi></>}{c.reason && <> · {c.reason}</>}</span>
            </li>
          ))}
        </ol>
      )}
    </>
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
  const [lock, setLock] = useState(false);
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
      await schoolsApi.setCalendar(level, id, year, { structure, locked: lock, terms: rows.map((r) => ({ ...r, name_ar: r.name_ar || null })) });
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
      {!lockedAbove && !editing && <Button variant="ghost" className="mt-4" onClick={() => { setLock(c?.locked_at === level); setEditing(true); }}>{t("school.setCalendar")}</Button>}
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
          {(level === "nation" || level === "region") && <Tick label={t("settingsPage.lock")} checked={lock} onChange={setLock} />}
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
