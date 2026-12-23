"use client";

// A pupil's home (Rasikh WS4 and WS9): for each class, what is open now (checks and practice),
// this week's focus with the reason for each, and their own study profile. Nothing about any
// other pupil is shown. Practice is a study aid and never counts as a result. The thinking card
// (WS12) offers the plan and review, sure-or-guess feedback and spaced recall.

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { StandardName, when } from "@/components/rasikh";
import { OwnProfileCard } from "@/components/own-profile";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { ThinkingCard } from "@/components/thinking-card";
import { PupilLessonsCard } from "@/components/b2-lessons";
import { LettersCard } from "@/components/letters";
import { ClassNotebooks } from "@/components/study-space"; // study space
import { LiveJoin } from "@/components/live-lessons";
import { RemoteToday } from "@/components/remote-day";
import { PupilAssignments } from "@/components/pupil-assignments"; // b2031 B3
import { CheckInCard } from "@/components/wellbeing-checkin";
import { ApiError } from "@/lib/api";
import { loopApi, newSittingKey, profileApi, type MyWork, type OwnProfile, camel } from "@/lib/rasikh";
import { portfolioApi } from "@/lib/family";
import { schoolsApi, type SchoolsMe } from "@/lib/schools";

export default function PupilHome() {
  const t = useT();
  useTabTitle(t("rasikh.pupil.homeTitle"));
  const [me, setMe] = useState<SchoolsMe | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.me().then(setMe, () => setError(t("rasikh.loadFailed")));
  }, [t]);
  if (error) return <ErrorNote message={error} />;
  if (!me) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  if (!me.pupil) return <p className="text-muted-foreground">{t("rasikh.pupil.notAPupil")}</p>;
  return (
    <div className="flex flex-col gap-8">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">
        {t("rasikh.pupil.hello", { name: me.pupil.display_name })}
      </h1>
      <nav aria-label={t("screens.moreLinks")} className="flex flex-wrap gap-x-5">
        <Link href="/app/timetable" className="inline-flex min-h-11 items-center underline">{t("b1.me.pupilLink")}</Link>
        <Link href="/app/notices" className="inline-flex min-h-11 items-center underline">{t("b5.notices.title")}</Link>
        <Link href="/app/surveys" className="inline-flex min-h-11 items-center underline">{t("b5.surveys.title")}</Link>
        <Link href="/app/pupil/help" className="inline-flex min-h-11 items-center font-semibold underline">{t("protection.pupil.link")}</Link>
      </nav>
      <CheckInCard />
      {me.pupil.classes.length === 0 && <p className="text-muted-foreground">{t("rasikh.pupil.noClasses")}</p>}
      {me.pupil.classes.map((c) => <ClassWork key={c.id} classId={c.id} name={c.name} grade={c.grade} />)}
      {/* B10 (Rasikh 2031) */}
      <Link href="/app/passport" className="inline-flex min-h-11 w-fit items-center underline">{t("b10.passport.link")}</Link>
    </div>
  );
}

function ClassWork({ classId, name, grade }: { classId: string; name: string; grade: number }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [subject, setSubject] = useSubject();
  const [work, setWork] = useState<MyWork | null>(null);
  const [profile, setProfile] = useState<OwnProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    loopApi.mine(classId, subject).then(setWork, () => setError(t("rasikh.loadFailed")));
    profileApi.mine(classId, subject).then(setProfile, () => setProfile(null));
  }, [classId, subject, t]);

  async function open(assignment: string, sittings: { sitting_id: string; status: string }[]) {
    const going = sittings.find((s) => s.status === "in_progress");
    if (going) { window.location.href = `/app/pupil/sitting/${going.sitting_id}`; return; }
    try {
      const s = await loopApi.start(assignment, newSittingKey(assignment));
      window.location.href = `/app/pupil/sitting/${s.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? (e.code === "no_questions" ? t("questions.pupilNone") : e.message) : t("rasikh.saveFailed"));
    }
  }

  return (
    <section aria-labelledby={`c-${classId}`} className="flex flex-col gap-4">
      <h2 id={`c-${classId}`} className="text-2xl font-semibold text-heading">{name}</h2>
      {/* learner pathways */}<Link href={`/app/pupil/pathway/${classId}`} className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("pathways.mine.link")}</Link>
      <RemoteToday cls={classId} />
      {grade >= 7 && <Link href={`/app/pupil/readiness/${classId}`} className="inline-flex min-h-11 w-fit items-center underline">{t("readiness.title")}</Link>}
      <PortfolioLink classId={classId} />
      <ErrorNote message={error} />
      <Card>
        <h3 className="mb-3 font-semibold text-heading">{t("rasikh.pupil.openNow")}</h3>
        {!work ? <p className="text-muted-foreground">{t("common.loading")}</p> : work.assignments.length === 0 ? (
          <p className="text-muted-foreground">{t("rasikh.pupil.nothingOpen")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {work.assignments.map((a) => {
              const done = a.sittings.find((s) => s.status !== "in_progress");
              const isCheck = a.kind !== "practice";
              return (
                <li key={a.assignment_id} className="flex flex-wrap items-center justify-between gap-3">
                  <span>
                    <span className="font-semibold text-heading">{subjectName(a.subject)}: {t(`rasikh.kind.${camel(a.kind)}`)}</span>{" "}
                    <span className="text-sm text-muted-foreground">{t("rasikh.closes", { when: when(a.closes_at, locale) })}</span>
                  </span>
                  {isCheck && done ? (
                    <Link href={`/app/pupil/sitting/${done.sitting_id}`} className="underline">{t("rasikh.pupil.seeResults")}</Link>
                  ) : (
                    <button type="button" onClick={() => open(a.assignment_id, a.sittings)} className="inline-flex min-h-11 items-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
                      {a.sittings.some((s) => s.status === "in_progress") ? t("rasikh.pupil.carryOn") : t("rasikh.pupil.start")}
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </Card>

      <SubjectPicker value={subject} onChange={setSubject} />
      {work && work.focus.length > 0 && (
        <Card>
          <h3 className="mb-3 font-semibold text-heading">{t("rasikh.pupil.focusTitle")}</h3>
          <ul className="flex flex-col gap-2">
            {work.focus.map((f) => (
              <li key={f.standard_id} className="flex flex-col">
                <StandardName labels={work.labels} id={f.standard_id} />
                <span className="text-sm text-muted-foreground">{t(`rasikh.reason.${camel(f.reason)}`)}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {profile && <OwnProfileCard profile={profile} />}

      <PupilLessonsCard classId={classId} />
      <LettersCard classId={classId} />
      <ClassNotebooks classId={classId} canCreate={false} hideWhenEmpty />
      {/* b2031 B3: assignments, feedback and knowledge map */}
      <LiveJoin classId={classId} />
      <PupilAssignments classId={classId} />

      <ThinkingCard classId={classId} />

    </section>
  );
}

/** Shown only where this class keeps a portfolio (younger grades, school setting). */
function PortfolioLink({ classId }: { classId: string }) {
  const t = useT();
  const [on, setOn] = useState(false);
  useEffect(() => { portfolioApi.list(classId, null).then(() => setOn(true), () => setOn(false)); }, [classId]);
  return on ? <Link href={`/app/pupil/portfolio/${classId}`} className="inline-flex min-h-11 w-fit items-center underline">{t("b5.portfolio.mine")}</Link> : null;
}
