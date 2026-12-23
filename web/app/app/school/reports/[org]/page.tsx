"use client";

// School reports for leaders (Rasikh WS5): take a period-end snapshot, the school summary by
// grade with progress, the licence and fee readiness view, and the self-review pack laid out
// against the rating criteria, where the school writes its own judgement. Results by teacher
// show only if the school has turned them on (off by default). Rasikh never predicts a rating.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note } from "@/components/rasikh";
import { FiguresRow, ReportHeader, StandardTitle, type Figures } from "@/components/report-bits";
import { NationalBenchmark } from "@/components/national-benchmark";
import { PeriodSittings } from "@/components/period-sittings";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { reportsApi, schoolYearStart, type Json, type Snapshot } from "@/lib/rasikh";
import { useLatest } from "@/lib/use-latest";

type Period = Json & { snapshot_id: string; school: Figures | null; grades: (Figures & { grade: number; by_standard: (Figures & { code: string; standard_id: string })[] })[] };

export default function SchoolReports({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  useTabTitle(t("rasikh.reports.schoolTitle"));
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [subject, setSubject] = useSubject();
  const latest = useLatest();
  const [year, setYear] = useState(schoolYearStart());
  const [snaps, setSnaps] = useState<Snapshot[]>([]);
  const [summary, setSummary] = useState<Json | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [s, sum] = await latest(Promise.all([reportsApi.snapshots(org, subject, true), reportsApi.summary(org, year, subject)]));
      setSnaps(s.filter((x) => x.school_year === year));
      setSummary(sum);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed"));
    }
  }, [org, subject, year, t, latest]);
  useEffect(() => { void load(); }, [load]);

  async function take(seq: number, preview: boolean) {
    setError(null);
    setDone(null);
    try {
      const made = await reportsApi.closePeriod(org, { school_year: year, period_seq: seq, preview });
      setDone(t("rasikh.reports.taken", { subjects: made.map((s) => subjectName(s.subject)).join(t("common.listJoin")) }));
      if (!made.some((s) => s.subject === subject)) setSubject(made[0].subject);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed"));
    }
  }

  const periods = (summary?.periods as Period[] | undefined) ?? [];
  return (
    <div className="flex flex-col gap-8">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("rasikh.reports.schoolTitle")}</h1>
      {/* B7 */}<Link href={`/app/school/reports/${org}/evidence`} className="w-fit min-h-11 font-semibold text-primary underline">{t("b7.pack.link")}</Link>
      <label className="flex items-center gap-3">
        <span className="text-sm font-medium text-heading">{t("rasikh.reports.schoolYear")}</span>
        <select value={year} onChange={(e) => setYear(Number(e.target.value))} className="min-h-11 rounded-sm border border-border bg-background px-3">
          {[0, 1, 2].map((d) => schoolYearStart() - d).map((y) => <option key={y} value={y}>{`${y}-${y + 1}`}</option>)}
        </select>
      </label>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}

      <section aria-labelledby="snap" className="flex flex-col gap-3">
        <h2 id="snap" className="text-2xl font-semibold text-heading">{t("rasikh.reports.snapshots")}</h2>
        <Card>
          <p className="mb-3 text-sm text-muted-foreground">{t("rasikh.reports.snapshotIntro")}</p>
          <div className="flex flex-wrap gap-2">
            {[1, 2, 3].map((seq) => (
              <Button key={seq} variant="ghost" onClick={() => take(seq, false)}>{t("rasikh.reports.takePeriod", { n: seq })}</Button>
            ))}
            <Button variant="accent" onClick={() => take(1, true)}>{t("rasikh.reports.takePreview")}</Button>
          </div>
          {snaps.length > 0 && (
            <ul className="mt-3 text-sm">
              {snaps.map((s) => (
                <li key={s.id}>{t("rasikh.reports.snapshotLine", { period: locale === "ar" ? s.period.name_ar : s.period.name_en, version: s.version })}{s.evidence !== "reported" ? ` · ${t("rasikh.reports.previewShort")}` : ""}</li>
              ))}
            </ul>
          )}
        </Card>
      </section>

      <SubjectPicker value={subject} onChange={setSubject} />
      <section aria-labelledby="summary" className="flex flex-col gap-3">
        <h2 id="summary" className="text-2xl font-semibold text-heading">{t("rasikh.reports.summary")}</h2>
        {periods.length === 0 ? <p className="text-muted-foreground">{t("rasikh.reports.noneYet")}</p> : periods.map((p) => (
          <Card key={p.snapshot_id}>
            <ReportHeader h={p} />
            {p.school && <div className="my-3"><FiguresRow f={p.school} /></div>}
            {p.grades.map((g) => (
              <details key={g.grade} className="mt-2">
                <summary className="min-h-11 cursor-pointer font-semibold text-heading">{t("rasikh.reports.grade", { grade: g.grade })}</summary>
                <FiguresRow f={g} />
                <ul className="mt-2 flex flex-col gap-2">
                  {g.by_standard.map((s) => <li key={s.standard_id} className="flex flex-col"><StandardTitle s={s} /><FiguresRow f={s} /></li>)}
                </ul>
              </details>
            ))}
            <TeacherResults org={org} snapshot={p.snapshot_id} />
          </Card>
        ))}
      </section>

      <NationalBenchmark org={org} year={year} subject={subject} />
      <PeriodSittings org={org} year={year} subject={subject} />
      <Readiness org={org} year={year} />
      <SelfReview org={org} year={year} subject={subject} />
    </div>
  );
}

function TeacherResults({ org, snapshot }: { org: string; snapshot: string }) {
  const t = useT();
  const [data, setData] = useState<Json | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  async function open() {
    try { setData(await reportsApi.teachers(org, snapshot)); }
    catch (e) { setMessage(e instanceof ApiError && e.status === 422 ? t("rasikh.reports.teacherResultsOff") : t("rasikh.loadFailed")); }
  }
  const rows = (data?.teachers as (Figures & { teacher_id: string; name: string; status: "shown" | "waiting_for_teacher" | "too_few_pupils" })[] | undefined) ?? [];
  return (
    <div className="mt-3">
      {!data && <button type="button" className="min-h-11 underline" onClick={open}>{t("rasikh.reports.teacherResults")}</button>}
      {message && <p className="text-sm text-muted-foreground">{message}</p>}
      {data && (
        <div className="flex flex-col gap-3">
          <Note>{t("rasikh.reports.teacherResultsNote")}</Note>
          <ul className="flex flex-col gap-2">
            {rows.map((r) => (
              <li key={r.teacher_id} className="flex flex-col">
                <span className="font-semibold text-heading">{r.name}</span>
                {r.status === "shown" ? <FiguresRow f={{ ...r, small_group: false }} /> : (
                  <span className="text-sm text-muted-foreground">{r.status === "too_few_pupils" ? t("rasikh.reports.teacherTooFew", { n: Number(data.minimum_pupils ?? 0) }) : t("rasikh.reports.teacherWaiting")}</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function Readiness({ org, year }: { org: string; year: number }) {
  const t = useT();
  const locale = useLocale();
  const [data, setData] = useState<Json | null>(null);
  const [off, setOff] = useState(false);
  useEffect(() => {
    reportsApi.readiness(org, year).then(setData, (e) => setOff(e instanceof ApiError && e.status === 422));
  }, [org, year]);
  if (off) return null;
  if (!data) return null;
  const subjects = (data.subjects as { code: string; name_en: string; name_ar: string; in_rasikh: boolean; periods: Period[] }[]) ?? [];
  return (
    <section aria-labelledby="ready" className="flex flex-col gap-3">
      <h2 id="ready" className="text-2xl font-semibold text-heading">{t("rasikh.reports.readiness")}</h2>
      <Card>
        <p className="mb-2 text-sm">{locale === "ar" ? String(data.criterion_ar ?? "") : String(data.criterion_en ?? "")}</p>
        <ul className="flex flex-col gap-2">
          {subjects.map((s) => (
            <li key={s.code}>
              <span className="font-semibold text-heading">{locale === "ar" ? s.name_ar : s.name_en}</span>{" "}
              {!s.in_rasikh ? <span className="text-sm text-muted-foreground">{t("rasikh.reports.notInRasikh")}</span> : (
                <span className="flex flex-col gap-1">{s.periods.map((p) => p.school && <FiguresRow key={p.snapshot_id} f={p.school} />)}</span>
              )}
            </li>
          ))}
        </ul>
        <div className="mt-3"><Note>{t("rasikh.reports.noPrediction")}</Note></div>
        <div className="mt-2"><Note>{t("rasikh.reports.unofficialMap")}</Note></div>
      </Card>
    </section>
  );
}

type Criterion = { code: string; en: string; ar: string; no_rasikh_evidence: boolean; judgement: string; actions: string; revision: number };

function SelfReview({ org, year, subject }: { org: string; year: number; subject: string }) {
  const t = useT();
  const locale = useLocale();
  const [pack, setPack] = useState<Json | null>(null);
  const latest = useLatest();
  const load = useCallback(() => { latest(reportsApi.selfReview(org, year, subject)).then(setPack, () => setPack(null)); }, [org, subject, year, latest]);
  useEffect(() => { load(); }, [load]);
  if (!pack) return null;
  const domains = (pack.domains as { code: string; name_en: string; name_ar: string; criteria: Criterion[] }[]) ?? [];
  return (
    <section aria-labelledby="review" className="flex flex-col gap-3">
      <h2 id="review" className="text-2xl font-semibold text-heading">{t("rasikh.reports.selfReview")}</h2>
      <Note>{t("rasikh.reports.selfReviewIntro")}</Note>
      {domains.map((d) => (
        <Card key={d.code}>
          <h3 className="mb-2 font-semibold text-heading">{locale === "ar" ? d.name_ar : d.name_en}</h3>
          <ul className="flex flex-col gap-4">
            {d.criteria.map((c) => <CriterionEditor key={c.code} org={org} year={year} c={c} onSaved={load} />)}
          </ul>
        </Card>
      ))}
    </section>
  );
}

function CriterionEditor({ org, year, c, onSaved }: { org: string; year: number; c: Criterion; onSaved: () => void }) {
  const t = useT();
  const locale = useLocale();
  const [judgement, setJudgement] = useState(c.judgement);
  const [actions, setActions] = useState(c.actions);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  async function save() {
    setError(null);
    setSaved(false);
    try {
      await reportsApi.saveSelfReview(org, c.code, { school_year: year, judgement, actions, revision: c.revision });
      setSaved(true);
      onSaved();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed"));
    }
  }
  return (
    <li className="flex flex-col gap-2">
      <p><span dir="ltr" className="font-mono text-sm">{c.code}</span> {locale === "ar" ? c.ar : c.en}</p>
      {c.no_rasikh_evidence && <p className="text-xs text-muted-foreground">{t("rasikh.reports.noRasikhEvidence")}</p>}
      <label className="block">
        <span className="mb-1 block text-sm font-medium text-heading">{t("rasikh.reports.ourJudgement")}</span>
        <textarea value={judgement} maxLength={2000} onChange={(e) => setJudgement(e.target.value)} className="min-h-20 w-full rounded-sm border border-border bg-background p-2" />
      </label>
      <label className="block">
        <span className="mb-1 block text-sm font-medium text-heading">{t("rasikh.reports.ourActions")}</span>
        <textarea value={actions} maxLength={2000} onChange={(e) => setActions(e.target.value)} className="min-h-20 w-full rounded-sm border border-border bg-background p-2" />
      </label>
      <ErrorNote message={error} />
      <span className="flex items-center gap-3">
        <Button variant="ghost" onClick={save}>{t("rasikh.reports.save")}</Button>
        {saved && <span role="status" className="text-sm">{t("rasikh.reports.saved")}</span>}
      </span>
    </li>
  );
}
