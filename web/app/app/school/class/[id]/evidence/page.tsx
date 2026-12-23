"use client";

// Supervised in-class and oral checks for a class (Rasikh 2031 B7). The teacher records one
// judgement per pupil and standard: secure, developing, not yet, or absent. The server decides
// what is reportable (supervised, official standards only); this page only collects and shows.
// Keyboard and touch are equal: every control is a native button, radio group or field.
// Pupils are listed by name in class order, never ranked.

import { use, useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, LiveStatus, Segmented, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { useFormSubject } from "@/components/subject-picker";
import { useLatest } from "@/lib/use-latest";
import { evidenceApi, newCheckKey, type ClassEvidence, type Kind, type Mode, type Outcome, type PickStandard } from "@/lib/evidence";
import { schoolsApi, type ClassDetail } from "@/lib/schools";
import { CheckResults } from "@/components/check-results";
import { OralTranscripts } from "@/components/oral-transcripts";

const SUBJECTS = ["arabic", "islamic", "qatar_history", "english", "maths", "science", "computing"] as const;
type Mark = Outcome | "none";
const MODES: Record<Kind, Mode[]> = { in_class: ["written", "practical", "observed"], oral: ["spoken"] };

export default function ClassEvidencePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [subject, setSubject] = useFormSubject();
  const latest = useLatest();
  const [standards, setStandards] = useState<PickStandard[]>([]);
  const [view, setView] = useState<ClassEvidence | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(klass ? t("b7.class.title", { name: klass.name }) : null);

  const fail = useCallback((e: unknown) => {
    setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : e instanceof ApiError ? e.message : t("rasikh.loadFailed"));
  }, [t]);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [k, s, v] = await latest(Promise.all([schoolsApi.klass(id), evidenceApi.standards(id, subject), evidenceApi.classView(id)]));
      setKlass(k);
      setStandards(s);
      setView(v);
    } catch (e) {
      fail(e);
    }
  }, [id, subject, fail, latest]);
  useEffect(() => { void load(); }, [load]);

  const names = useMemo(() => new Map((klass?.pupils ?? []).map((p) => [p.id, p.display_name])), [klass]);
  const codes = useMemo(() => new Map(standards.map((s) => [s.standard_id, s])), [standards]);
  const title = (s: PickStandard) => (locale === "ar" ? s.title_ar ?? s.title_en : s.title_en ?? s.title_ar) ?? s.code;

  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-8">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("rasikh.teacher.backToClass")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b7.class.title", { name: klass.name })}</h1>
      <p className="max-w-prose text-sm text-muted-foreground">{t("b7.class.intro")}</p>
      <label className="flex items-center gap-3">
        <span className="text-sm font-medium text-heading">{t("b7.subject")}</span>
        <select value={subject} onChange={(e) => setSubject(e.target.value)} className="min-h-11 rounded-sm border border-border bg-background px-3">
          {SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${camel(s)}`)}</option>)}
        </select>
      </label>
      <ErrorNote message={error} />
      <RecordCheck key={subject} classId={id} pupils={klass.pupils} standards={standards} title={title} onSaved={load} />
      {view && <FollowUp view={view} names={names} codes={codes} title={title} />}
      {view && <RecentChecks view={view} names={names} onChanged={load} />}
    </div>
  );
}

function RecordCheck({ classId, pupils, standards, title, onSaved }: {
  classId: string;
  pupils: ClassDetail["pupils"];
  standards: PickStandard[];
  title: (s: PickStandard) => string;
  onSaved: () => Promise<void>;
}) {
  const t = useT();
  const [kind, setKind] = useState<Kind>("in_class");
  const [mode, setMode] = useState<Mode>("written");
  const [name, setName] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [supervised, setSupervised] = useState(false);
  const [marks, setMarks] = useState<Record<string, Mark>>({});
  const [steps, setSteps] = useState<Record<string, string>>({});
  const [key, setKey] = useState(newCheckKey);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");

  const markKey = (p: string, s: string) => `${p}|${s}`;
  const outcomeOptions: { value: Mark; label: string }[] = [
    { value: "none", label: t("b7.outcome.none") },
    { value: "secure", label: t("b7.outcome.secure") },
    { value: "developing", label: t("b7.outcome.developing") },
    { value: "not_yet", label: t("b7.outcome.notYet") },
    { value: "absent", label: t("b7.outcome.absent") },
  ];

  function toggle(sid: string) {
    setPicked((cur) => (cur.includes(sid) ? cur.filter((x) => x !== sid) : cur.length >= 5 ? cur : [...cur, sid]));
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setStatus("");
    const results = pupils.flatMap((p) => picked.flatMap((s) => {
      const m = marks[markKey(p.id, s)];
      if (!m || m === "none") return [];
      const step = steps[markKey(p.id, s)]?.trim();
      return [{ pupil_id: p.id, standard_id: s, outcome: m, next_step: step || null }];
    }));
    if (!name.trim() || picked.length === 0 || results.length === 0) {
      setError(t("b7.record.incomplete"));
      return;
    }
    if (!supervised) {
      setError(t("b7.record.mustSupervise"));
      return;
    }
    setBusy(true);
    try {
      await evidenceApi.record(classId, { kind, mode, conditions: "closed", title: name.trim(), standard_ids: picked, supervised, results }, key);
      setStatus(t("b7.record.saved", { n: results.length }));
      setMarks({});
      setSteps({});
      setName("");
      setSupervised(false);
      setKey(newCheckKey());
      await onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("rasikh.saveFailed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="b7-record" className="flex flex-col gap-3">
      <h2 id="b7-record" className="text-2xl font-semibold text-heading">{t("b7.record.title")}</h2>
      <Surface className="p-4">
        <form onSubmit={submit} className="flex flex-col gap-5">
          <div className="flex flex-wrap gap-6">
            <Segmented label={t("b7.record.kind")} value={kind} onChange={(k) => { setKind(k); setMode(MODES[k][0]); }}
              options={[{ value: "in_class", label: t("b7.kind.inClass") }, { value: "oral", label: t("b7.kind.oral") }]} />
            <Segmented label={t("b7.record.mode")} value={mode} onChange={setMode}
              options={MODES[kind].map((m) => ({ value: m, label: t(`b7.mode.${m}`) }))} />
          </div>
          <label className="flex flex-col gap-1">
            <span className="text-sm font-medium text-heading">{t("b7.record.name")}</span>
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required className="min-h-11 rounded-sm border border-border bg-background px-3" />
          </label>
          <fieldset className="flex flex-col gap-2">
            <legend className="text-sm font-medium text-heading">{t("b7.record.standards")}</legend>
            {standards.length === 0 && <p className="text-sm text-muted-foreground">{t("b7.record.noStandards")}</p>}
            <div className="flex max-h-64 flex-col gap-1 overflow-y-auto">
              {standards.map((s) => (
                <label key={s.standard_id} className="flex min-h-11 shrink-0 items-start gap-3 py-1">
                  <input type="checkbox" className="mt-1 size-5" checked={picked.includes(s.standard_id)} onChange={() => toggle(s.standard_id)}
                    disabled={!picked.includes(s.standard_id) && picked.length >= 5} />
                  <span className="text-sm"><bdi className="font-mono">{s.code}</bdi> {title(s)}
                    {s.placeholder && <span className="ms-2 rounded-sm bg-surface-3 px-2 text-xs">{t("b7.record.placeholder")}</span>}</span>
                </label>
              ))}
            </div>
            <p className="text-xs text-muted-foreground">{t("b7.record.maxStandards")}</p>
          </fieldset>
          {picked.length > 0 && (
            <div className="flex flex-col gap-4">
              {pupils.map((p) => (
                <fieldset key={p.id} className="flex flex-col gap-2 border-t border-border pt-3">
                  <legend className="font-medium text-heading">{p.display_name}</legend>
                  {picked.map((s) => {
                    const k = markKey(p.id, s);
                    const std = standards.find((x) => x.standard_id === s);
                    return (
                      <div key={s} className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
                        <bdi className="w-28 shrink-0 font-mono text-sm">{std?.code ?? ""}</bdi>
                        <Segmented label={t("b7.record.outcomeFor", { pupil: p.display_name, code: std?.code ?? "" })}
                          value={marks[k] ?? "none"} options={outcomeOptions} onChange={(v) => setMarks((m) => ({ ...m, [k]: v }))} />
                        {(marks[k] === "developing" || marks[k] === "not_yet") && (
                          <input aria-label={t("b7.record.nextStepFor", { pupil: p.display_name })} placeholder={t("b7.record.nextStep")}
                            value={steps[k] ?? ""} maxLength={280} onChange={(e) => setSteps((x) => ({ ...x, [k]: e.target.value }))}
                            className="min-h-11 flex-1 rounded-sm border border-border bg-background px-3" />
                        )}
                      </div>
                    );
                  })}
                </fieldset>
              ))}
            </div>
          )}
          <label className="flex min-h-11 items-start gap-3">
            <input type="checkbox" className="mt-1 size-5" checked={supervised} onChange={(e) => setSupervised(e.target.checked)} />
            <span className="text-sm">{t("b7.record.supervised")}</span>
          </label>
          <ErrorNote message={error} />
          <div><Btn type="submit" disabled={busy}>{busy ? t("common.loading") : t("b7.record.save")}</Btn></div>
          <LiveStatus>{status}</LiveStatus>
          {status && <p className="text-sm" aria-hidden="true">{status}</p>}
        </form>
      </Surface>
    </section>
  );
}

function FollowUp({ view, names, codes, title }: {
  view: ClassEvidence;
  names: Map<string, string>;
  codes: Map<string, PickStandard>;
  title: (s: PickStandard) => string;
}) {
  const t = useT();
  return (
    <section aria-labelledby="b7-follow" className="flex flex-col gap-3">
      <h2 id="b7-follow" className="text-2xl font-semibold text-heading">{t("b7.follow.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b7.follow.intro")}</p>
      {view.follow_up.length === 0 ? <p className="text-sm">{t("b7.follow.none")}</p> : (
        <ul className="flex flex-col gap-1 text-sm">
          {view.follow_up.map((f) => {
            const s = codes.get(f.standard_id);
            return <li key={`${f.pupil_id}|${f.standard_id}`}>{names.get(f.pupil_id) ?? t("b7.follow.leftClass")} · {s ? <><bdi className="font-mono">{s.code}</bdi> {title(s)}</> : t("b7.follow.otherSubject")}</li>;
          })}
        </ul>
      )}
    </section>
  );
}

function RecentChecks({ view, names, onChanged }: { view: ClassEvidence; names: Map<string, string>; onChanged: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const [open, setOpen] = useState<string | null>(null);
  const [results, setResults] = useState<string | null>(null);
  return (
    <section aria-labelledby="b7-recent" className="flex flex-col gap-3">
      <h2 id="b7-recent" className="text-2xl font-semibold text-heading">{t("b7.recent.title")}</h2>
      {view.checks.length === 0 ? <p className="text-sm">{t("b7.recent.none")}</p> : (
        <ul className="flex flex-col gap-2 text-sm">
          {view.checks.map((c) => (
            <li key={c.check_id} className={c.voided ? "line-through" : ""}>
              {c.title} · {t(`b7.kind.${camel(c.kind)}`)} · {new Date(c.held_at).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB")}
              {!c.reportable && !c.voided && <span className="ms-2 text-muted-foreground">({t("b7.recent.notReported")})</span>}
              {c.voided && <span className="sr-only"> {t("b7.recent.voided")}</span>}
              {c.kind === "oral" && !c.voided && (
                <button type="button" aria-expanded={open === c.check_id} onClick={() => setOpen(open === c.check_id ? null : c.check_id)}
                  className="target ms-3 underline">{t(open === c.check_id ? "b7.oral.hide" : "b7.oral.open")}</button>
              )}
              {!c.voided && (
                <button type="button" aria-expanded={results === c.check_id} onClick={() => setResults(results === c.check_id ? null : c.check_id)}
                  className="target ms-3 underline">{t(results === c.check_id ? "b7.results.hide" : "b7.results.open")}</button>
              )}
              {results === c.check_id && !c.voided && <div className="mt-2"><CheckResults checkId={c.check_id} names={names} onChanged={onChanged} /></div>}
              {open === c.check_id && <div className="mt-2"><OralTranscripts checkId={c.check_id} names={names} /></div>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
