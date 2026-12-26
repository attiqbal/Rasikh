"use client";

// A pupil's home (Rasikh WS4 and WS9): for each class, what is open now (checks and practice),
// this week's focus with the reason for each, and their own study profile. Nothing about any
// other pupil is shown. Practice is a study aid and never counts as a result. The thinking card
// (WS12) offers the plan and review, sure-or-guess feedback and spaced recall.

import { useEffect, useState } from "react";
import Link from "next/link";
import { Award, Bell, CalendarDays, ClipboardPen, GraduationCap, HeartHandshake, Images, Route } from "lucide-react";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { StandardName, when } from "@/components/rasikh";
import { OwnProfileCard } from "@/components/own-profile";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { ThinkingCard } from "@/components/thinking-card";
import { PupilLessonsCard } from "@/components/b2-lessons";
import { LettersCard } from "@/components/letters";
import { ClassNotebooks } from "@/components/study-space"; // study space
import { LinkTiles } from "@/components/link-tiles";
import { LiveJoin } from "@/components/live-lessons";
import { RemoteToday } from "@/components/remote-day";
import { PupilAssignments } from "@/components/pupil-assignments"; // b2031 B3
import { CheckInCard } from "@/components/wellbeing-checkin";
import { ApiError } from "@/lib/api";
import { loopApi, newSittingKey, profileApi, type MyWork, type OwnProfile, camel } from "@/lib/rasikh";
import { portfolioApi } from "@/lib/family";
import { schoolsApi, type SchoolsMe } from "@/lib/schools";
import { useLatest } from "@/lib/use-latest";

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
      <CheckInCard />
      {me.pupil.classes.length === 0 && <p className="text-muted-foreground">{t("rasikh.pupil.noClasses")}</p>}
      {me.pupil.classes.map((c) => (
        <ClassWork key={c.id} classId={c.id} name={c.name} grade={c.grade}
          portfolioTo={me.experience?.portfolio_max_grade ?? 12} />
      ))}
      <LinkTiles label={t("screens.moreLinks")} tiles={[
        { href: "/app/timetable", label: t("b1.me.pupilLink"), icon: CalendarDays },
        { href: "/app/notices", label: t("b5.notices.title"), icon: Bell },
        { href: "/app/surveys", label: t("b5.surveys.title"), icon: ClipboardPen },
        { href: "/app/passport", label: t("b10.passport.link"), icon: Award }, // B10
        { href: "/app/pupil/help", label: t("protection.pupil.link"), icon: HeartHandshake, strong: true },
      ]} />
    </div>
  );
}

function ClassWork({ classId, name, grade, portfolioTo }: { classId: string; name: string; grade: number; portfolioTo: number }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [subject, setSubject] = useSubject();
  const latestWork = useLatest();
  const latestProfile = useLatest();
  const [work, setWork] = useState<MyWork | null>(null);
  const [profile, setProfile] = useState<OwnProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [portfolio, setPortfolio] = useState(false); // younger grades, and only where the school keeps one
  useEffect(() => {
    if (grade > portfolioTo) { setPortfolio(false); return; }
    portfolioApi.list(classId, null).then(() => setPortfolio(true), () => setPortfolio(false));
  }, [classId, grade, portfolioTo]);
  useEffect(() => {
    latestWork(loopApi.mine(classId, subject)).then(setWork, () => setError(t("rasikh.loadFailed")));
    latestProfile(profileApi.mine(classId, subject)).then(setProfile, () => setProfile(null));
  }, [classId, subject, t, latestWork, latestProfile]);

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
      <LinkTiles label={name} tiles={[
        { href: `/app/pupil/pathway/${classId}`, label: t("pathways.mine.link"), icon: Route, strong: true },
        ...(grade >= 7 ? [{ href: `/app/pupil/readiness/${classId}`, label: t("readiness.title"), icon: GraduationCap }] : []),
        ...(portfolio ? [{ href: `/app/pupil/portfolio/${classId}`, label: t("b5.portfolio.mine"), icon: Images }] : []),
      ]} />
      <RemoteToday cls={classId} />
      <ErrorNote message={error} />
      <Card>
        <h3 id="open" className="mb-3 scroll-mt-24 font-semibold text-heading">{t("rasikh.pupil.openNow")}</h3>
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

      {/* What is due comes straight after what is open now; study aids and looking back follow. */}
      <LiveJoin classId={classId} />
      <div id="work" className="flex scroll-mt-24 flex-col gap-4"><PupilAssignments classId={classId} /></div>

      <SubjectPicker value={subject} onChange={setSubject} />
      {/* The study card below repeats this week's focus, so show it alone only when there is no study card. */}
      {work && work.focus.length > 0 && !profile && (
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
      <ThinkingCard classId={classId} />

    </section>
  );
}
