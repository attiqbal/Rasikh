"use client";

// A parent's view of their own child at school (Rasikh WS5 and WS9): the child's study profile in
// each class, as the child sees it, and the school's period reports. Bands against the standards,
// never a rank or a comparison with other children. The server checks the parent link each time.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Band, Note } from "@/components/rasikh";
import { LiveJoin } from "@/components/live-lessons";
import { ChildFeedbackList } from "@/components/handed-in";
import { ChildKnowledgeMap } from "@/components/pupil-assignments";
import { OwnMarks } from "@/components/own-marks";
import { OwnProfileCard } from "@/components/own-profile";
import { RecordingConsent } from "@/components/reading-check";
import { Badges } from "@/components/badges";
import { RemoteToday } from "@/components/remote-day";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { ChildReflections } from "@/components/thinking-card";
import { StandardTitle } from "@/components/report-bits";
import { CheckInChoice } from "@/components/wellbeing-checkin";
import { ApiError } from "@/lib/api";
import { profileApi, reportsApi, type Header, type Json, type OwnProfile, camel } from "@/lib/rasikh";
import { readinessApi } from "@/lib/readiness";
import { schoolsApi, type SchoolsMe } from "@/lib/schools";

export default function Child({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [me, setMe] = useState<SchoolsMe | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { schoolsApi.me().then(setMe, () => setError(t("rasikh.loadFailed"))); }, [t]);
  const child = me?.children.find((c) => c.id === id);
  useTabTitle(child?.display_name);
  if (error) return <ErrorNote message={error} />;
  if (!me) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  if (!child) return <ErrorNote message={t("rasikh.notFound")} />;
  return (
    <div className="flex flex-col gap-8">
      <Link href="/app" className="w-fit text-sm underline">{t("rasikh.parent.back")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{child.display_name}</h1>
      <Link href={`/app/child/${id}/timetable`} className="w-fit underline">{t("b1.child.link")}</Link>
      <Link href={`/app/child/${id}/week`} className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("b5.week.open")}</Link>
      <nav aria-label={t("b5.families.parentNav")} className="flex flex-wrap gap-x-5">
        <Link href="/app/messages" className="inline-flex min-h-11 items-center underline">{t("b5.threads.title")}</Link>
        <Link href="/app/notices" className="inline-flex min-h-11 items-center underline">{t("b5.notices.title")}</Link>
        <Link href={`/app/child/${id}/portfolio`} className="inline-flex min-h-11 items-center underline">{t("b5.portfolio.title")}</Link>
        <Link href="/app/surveys" className="inline-flex min-h-11 items-center underline">{t("b5.surveys.title")}</Link>
        <Link href={`/app/child/${id}/ai`} className="inline-flex min-h-11 items-center underline">{t("aiConsent.title")}</Link>
        <Link href={`/app/child/${id}/safety`} className="inline-flex min-h-11 items-center underline">{t("protection.parent.title")}</Link>
      </nav>
      {child.classes.map((c) => <ChildClass key={c.id} pupil={id} classId={c.id} name={c.name} grade={c.grade} />)}
      <Reports pupil={id} />
      <RecordingConsent pupil={id} />
      <CheckInChoice pupil={id} />
      <Badges pupil={id} />
    </div>
  );
}

function ChildClass({ pupil, classId, name, grade }: { pupil: string; classId: string; name: string; grade: number }) {
  const t = useT();
  const [subject, setSubject] = useSubject();
  const [profile, setProfile] = useState<OwnProfile | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { setFailed(false); profileApi.child(pupil, classId, subject).then(setProfile, () => setFailed(true)); }, [pupil, classId, subject]);
  return (
    <section aria-labelledby={`c-${classId}`} className="flex flex-col gap-3">
      <h2 id={`c-${classId}`} className="text-2xl font-semibold text-heading">{name}</h2>
      {/* learner pathways */}<Link href={`/app/child/${pupil}/pathway/${classId}`} className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("pathways.child.link")}</Link>
      {grade >= 10 && <ReadinessLink pupil={pupil} classId={classId} />}
      <RemoteToday cls={classId} pupil={pupil} />
      <LiveJoin classId={classId} pupil={pupil} />
      <SubjectPicker value={subject} onChange={setSubject} />
      {failed ? <p className="text-muted-foreground">{t("rasikh.loadFailed")}</p> : profile ? <OwnProfileCard profile={profile} /> : <p className="text-muted-foreground">{t("common.loading")}</p>}
      <OwnMarks classId={classId} pupil={pupil} />
      <ChildKnowledgeMap classId={classId} pupil={pupil} />
      <ChildFeedbackList classId={classId} pupil={pupil} />
      <ChildReflections pupil={pupil} classId={classId} />
    </section>
  );
}

/** Shown only where the education authority lets parents see readiness guidance. */
function ReadinessLink({ pupil, classId }: { pupil: string; classId: string }) {
  const t = useT();
  const [on, setOn] = useState(false);
  useEffect(() => { readinessApi.child(pupil, classId).then(() => setOn(true), () => setOn(false)); }, [pupil, classId]);
  return on ? <Link href={`/app/child/${pupil}/readiness/${classId}`} className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("readiness.title")}</Link> : null;
}

function Reports({ pupil }: { pupil: string }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [list, setList] = useState<Header[] | null>(null);
  const [report, setReport] = useState<Json | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { reportsApi.childReports(pupil).then(setList, () => setList([])); }, [pupil]);
  const items = (report?.standards as { standard_id: string; code: string; title_ar?: string; title_en?: string | null; band: number; band_range: [number, number]; status: string; focus_now: boolean; too_few_answers: boolean }[] | undefined) ?? [];
  return (
    <section aria-labelledby="reports" className="flex flex-col gap-3">
      <h2 id="reports" className="text-2xl font-semibold text-heading">{t("rasikh.parent.reports")}</h2>
      <ErrorNote message={error} />
      <Card>
        {!list ? <p className="text-muted-foreground">{t("common.loading")}</p> : list.length === 0 ? (
          <p className="text-muted-foreground">{t("rasikh.parent.noReports")}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {list.map((h) => (
              <li key={h.snapshot_id} className="flex flex-wrap items-center justify-between gap-2">
                <span><span className="font-semibold text-heading">{subjectName(h.subject)}</span>: {locale === "ar" ? h.period.name_ar : h.period.name_en} {h.school_year}</span>
                <span className="flex gap-3 text-sm">
                  <button type="button" className="min-h-11 underline" onClick={() => reportsApi.childReport(pupil, h.snapshot_id).then(setReport, (e) => setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed")))}>{t("rasikh.reports.open")}</button>
                  <a className="inline-flex min-h-11 items-center underline" href={reportsApi.childReportUrl(pupil, h.snapshot_id)}>{t("rasikh.parent.print")}</a>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
      {report && (
        <Card>
          <h3 className="mb-2 text-xl font-semibold text-heading">{subjectName(String(report.subject))}</h3>
          <ul className="flex flex-col gap-2">
            {items.map((s) => (
              <li key={s.standard_id} className="flex flex-wrap items-center justify-between gap-2">
                <StandardTitle s={s} />
                <span className="flex items-center gap-2">
                  <Band band={s.band} range={s.band_range} />
                  <span className="text-sm">{t(`rasikh.status.${camel(s.status)}`)}</span>
                  {s.focus_now && <span className="text-xs text-muted-foreground">{t("rasikh.parent.focusNow")}</span>}
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-3"><Note>{locale === "ar" ? String(report.note_ar ?? "") : String(report.note_en ?? "")}</Note></div>
        </Card>
      )}
    </section>
  );
}
