"use client";

// The class overview (Rasikh 2031 B1): who teaches what and for how many periods, the weekly
// minutes against the ministry's rules, and the class's week. School admins allocate teachers
// here; the roster and sign-ins are on the Pupils tab.

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { MinutesChecks } from "@/components/minutes-checks";
import { TimetableWeek, subjectName } from "@/components/timetable-week";
import { CheckInLink } from "@/components/wellbeing-checkin";
import { ApiError } from "@/lib/api";
import { attendanceApi, b1Code, timetableApi, type Overview, type Subject } from "@/lib/timetable";

export default function ClassOverview({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const [data, setData] = useState<Overview | null>(null);
  const [attendance, setAttendance] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(data?.class.name);

  const load = useCallback(async () => {
    try {
      const o = await timetableApi.overview(id);
      setData(o);
      attendanceApi.enabled(o.class.organisation_id).then((r) => setAttendance(r.enabled), () => setAttendance(false));
    } catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? t("school.classNotFound") : t("school.loadFailed"));
    }
  }, [id, t]);
  useEffect(() => { void load(); }, [load]);

  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const k = data.class;
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <div>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{k.name}</h1>
        <p className="mt-2 text-muted-foreground">
          {t("school.gradeYear", { grade: k.grade, year: k.academic_year })} · {t("b1.overview.pupils", { count: data.pupils })}
        </p>
        <div className="mt-3 flex flex-wrap gap-4">
          {attendance && <Link href={`/app/school/class/${id}/register`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b1.register.open")}</Link>}
          {data.can_edit_timetable && <Link href={`/app/school/timetable/${k.organisation_id}`} className="inline-flex min-h-11 items-center underline">{t("b1.overview.schoolTimetable")}</Link>}
          {/* b2031/B4: picture sign-in for the youngest classes */}
          {k.grade <= 3 && (
            <Link href={`/app/school/class/${id}/sign-in`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b4.class.teacherLink")}</Link>
          )}
          {k.grade <= 3 && <Link href={`/app/school/class/${id}/reading`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("reading.link")}</Link>}
          {/* b2031 B5: the weekly parent message */}
          <Link href={`/app/school/class/${id}/weekly`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b5.weekly.open")}</Link>
          {/* B7 */}<Link href={`/app/school/class/${id}/evidence`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b7.class.link")}</Link>
          {/* B8 */}<Link href={`/app/school/class/${id}/live`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("live.title")}</Link>
          <Link href={`/app/school/class/${id}/remote`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b8.class.title")}</Link>
          <Link href={`/app/school/class/${id}/badges`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("badges.title")}</Link>
          {k.grade >= 10 && <Link href={`/app/school/class/${id}/exam-prep`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("schoolNav.examPrep")}</Link>}
          {k.grade >= 10 && <Link href={`/app/school/class/${id}/readiness`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("readiness.classTitle")}</Link>}
          <CheckInLink cls={id} />
          {/* learner pathways */}<Link href={`/app/school/class/${id}/pathway`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("pathways.board.link")}</Link>
        </div>
      </div>
      <ErrorNote message={error} />

      <Surface className="p-6">
        <h2 className="mb-3 font-semibold text-heading">{t("b1.overview.subjects")}</h2>
        {data.subjects.length === 0 && <p className="text-muted-foreground">{t("b1.overview.noSubjects")}</p>}
        <ul className="flex flex-col gap-1">
          {data.subjects.map((a) => (
            <li key={a.id} className="flex min-h-11 flex-wrap items-center justify-between gap-3">
              <span>
                <span className="font-medium text-heading">{subjectName(a.subject, locale)}</span>
                {a.teacher && <span className="ms-2 text-sm text-muted-foreground" dir="ltr">{a.teacher}</span>}
              </span>
              <span className="flex items-center gap-3 text-sm">
                <span className={a.scheduled < a.periods_per_week ? "text-danger" : "text-muted-foreground"}>
                  {t("b1.overview.placed", { placed: a.scheduled, wanted: a.periods_per_week })}
                </span>
                {data.can_allocate && (
                  <Btn tone="quiet" className="px-2 underline" onClick={async () => {
                    setError(null);
                    try { await timetableApi.endAllocation(a.id); await load(); } catch { setError(t("school.saveFailed")); }
                  }}>{t("b1.overview.end")}</Btn>
                )}
              </span>
            </li>
          ))}
        </ul>
        {data.can_allocate && <Allocate classId={id} orgId={k.organisation_id} onDone={load} onError={setError} />}
      </Surface>

      <Surface className="p-6">
        <h2 className="mb-1 font-semibold text-heading">{t("b1.minutes.title")}</h2>
        <p className="mb-3 text-sm text-muted-foreground">{t("b1.minutes.intro")}</p>
        <MinutesChecks row={data.minutes} />
      </Surface>

      <Surface className="p-6">
        <h2 className="mb-3 font-semibold text-heading">{t("b1.overview.week")}</h2>
        <TimetableWeek week={data.timetable} caption={t("b1.overview.weekCaption", { name: k.name })} show="subject" />
      </Surface>
    </div>
  );
}

function Allocate({ classId, orgId, onDone, onError }: {
  classId: string; orgId: string; onDone: () => Promise<void>; onError: (m: string | null) => void;
}) {
  const t = useT();
  const locale = useLocale();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [subject, setSubject] = useState("");
  const [email, setEmail] = useState("");
  const [periods, setPeriods] = useState("5");
  useEffect(() => { timetableApi.subjects(orgId).then(setSubjects, () => setSubjects([])); }, [orgId]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    onError(null);
    try {
      await timetableApi.allocate(classId, { subject_id: subject, teacher_email: email, periods_per_week: Number(periods) });
      setEmail("");
      await onDone();
    } catch (err) {
      const code = b1Code(err);
      onError(code ? t(`b1.err.${code}`) : err instanceof ApiError ? err.message : t("school.saveFailed"));
    }
  }
  if (subjects.length === 0) {
    return (
      <p className="mt-4 border-t border-border pt-4 text-sm text-muted-foreground">
        {t("b1.overview.noSchoolSubjects")} <Link href={`/app/school/timetable/${orgId}`} className="underline">{t("b1.overview.schoolTimetable")}</Link>
      </p>
    );
  }
  return (
    <form onSubmit={submit} className="mt-5 grid gap-3 border-t border-border pt-5 sm:grid-cols-[1fr_1fr_8rem_auto] sm:items-end">
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.overview.subject")}</span>
        <select required value={subject} onChange={(e) => setSubject(e.target.value)}
          className="min-h-11 w-full rounded-sm border border-border bg-background px-3">
          <option value="">{t("b1.overview.choose")}</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{subjectName(s, locale)}</option>)}
        </select>
      </label>
      <Field label={t("b1.overview.teacherEmail")} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} dir="ltr" />
      <Field label={t("b1.overview.periodsPerWeek")} type="number" min={0} max={40} required value={periods} onChange={(e) => setPeriods(e.target.value)} />
      <Btn type="submit">{t("b1.overview.allocate")}</Btn>
    </form>
  );
}
