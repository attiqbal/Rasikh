"use client";

import { use, useEffect, useState } from "react";
import { CalendarCheck, Check } from "lucide-react";
import { ApiError, get, newKey, post, type PlanState, type PracticeSet, type SkillMap, type SkillRow } from "@/lib/api";
import { useMe } from "@/lib/session";
import { useCourse } from "@/components/course";
import { examQuery } from "@/lib/courses";
import { DailyCard } from "@/components/streak";
import { LiveExam } from "@/components/live-exam";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

// Home: what to do now, and nothing else. A running mock, the daily set, the next skill and
// today's plan tasks. Everything else is one tap away in the tabs (Learn, Practice, Mock), and
// account things are in the account menu.
export default function Today({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me } = useMe();
  const course = useCourse();
  const student = me.students.find((s) => s.id === id);
  const t = useT();
  useTabTitle(student ? t("nav.home") : t("home.notFound"));
  if (!student) return <StudentNotFound />;
  return (
    <div className="flex flex-col gap-5">
      <div>
        {/* Students with more than one course see which one this page is about. */}
        <p className="eyebrow text-muted-foreground">{t("nav.home")}{course.enrolled.length > 1 || !course.isSat ? ` · ${course.name}` : ""}</p>
        <h1 className="break-words font-display text-6xl uppercase leading-[0.85] tracking-[-0.04em]">{student.nickname}</h1>
      </div>
      <LiveExam studentId={id} />
      <DailyCard studentId={id} exam={course.exam} />
      <NextSkill id={id} />
      {/* Study plans are built from the SAT course's lessons and mocks for now. */}
      <PlanToday id={id} exam={course.exam} />
    </div>
  );
}

/** An address with a student this account does not have (an old link, or another account's). */
function StudentNotFound() {
  const t = useT();
  return (
    <div className="flex flex-col items-start gap-3">
      <h1 className="font-display text-4xl uppercase leading-[0.9]">{t("home.notFound")}</h1>
      <p className="text-muted-foreground">{t("home.notFoundBody")}</p>
      <a href="/app" className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("home.goToAccount")}</a>
    </div>
  );
}

/** Today's tasks from the study plan, or an invitation to pick one. Hidden if plans are off. */
function PlanToday({ id, exam }: { id: string; exam: string }) {
  const [state, setState] = useState<PlanState | null>(null);
  const t = useT();
  useEffect(() => {
    get<PlanState>(`/students/${id}/study-plan?tz=${encodeURIComponent(tz())}${examQuery(exam, "&")}`)
      .then(setState)
      .catch(() => setState(null));
  }, [id, exam]);
  if (!state) return null;
  if (!state.enrolled) {
    return (
      <Card className="flex flex-col gap-3">
        <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]">
          <CalendarCheck aria-hidden className="size-6 text-primary" /> {t("home.noPlan")}
        </h2>
        <p className="text-sm text-muted-foreground">
          {t("home.planOptions")}
        </p>
        <a href={`/app/s/${id}/plan`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
          {t("home.choosePlan")}
        </a>
      </Card>
    );
  }
  if (state.error) return null;
  const tasks = state.today?.tasks ?? [];
  const done = tasks.filter((task) => task.done).length;
  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]">
          <CalendarCheck aria-hidden className="size-6 text-primary" /> {t("home.planToday")}
        </h2>
        {state.status === "in_progress" && <span className="text-sm text-muted-foreground">{t("home.dayOf", { day: state.day ?? 0, days: state.days ?? 0 })}</span>}
      </div>
      {state.status === "not_started" && <p className="text-sm">{t("home.startsOn", { title: state.title ?? "", date: state.start_date ?? "" })}</p>}
      {state.status === "finished" && <p className="text-sm">{t("home.planFinished")}</p>}
      {state.status === "in_progress" && tasks.length === 0 && <p className="text-sm text-muted-foreground">{t("home.restDay")}</p>}
      {tasks.length > 0 && (
        <>
          <ul className="flex flex-col gap-1.5">
            {tasks.slice(0, 4).map((task) => (
              <li key={task.key} className="flex items-center gap-2 text-sm">
                <span aria-hidden className={`grid size-5 shrink-0 place-items-center rounded-full border ${task.done ? "border-primary bg-primary text-primary-foreground" : "border-border"}`}>
                  {task.done && <Check className="size-3" strokeWidth={3} />}
                </span>
                <span className={task.done ? "text-muted-foreground line-through" : ""}>{task.title}</span>
                <span className="ms-auto shrink-0 text-muted-foreground">{t("home.minutes", { n: task.minutes })}</span>
              </li>
            ))}
          </ul>
          {tasks.length > 4 && <p className="text-sm text-muted-foreground">{t("home.andMore", { n: tasks.length - 4 })}</p>}
          <p className="text-sm text-muted-foreground">{t("home.doneOf", { done, total: tasks.length })}{state.progress.overdue > 0 ? ` · ${t("home.toCatchUp", { n: state.progress.overdue })}` : ""}</p>
        </>
      )}
      <a href={`/app/s/${id}/plan`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
        {t("home.openPlan")}
      </a>
    </Card>
  );
}

// Labels: home.level.* (notStarted, building, solid, mastered).

/** The skill-map pick: practise it now or read its lesson first. */
function NextSkill({ id }: { id: string }) {
  const { exam, q } = useCourse();
  const t = useT();
  const [skill, setSkill] = useState<SkillRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills${q}`)
      .then((m) => setSkill(m.skills.find((s) => s.skill_id === m.focus) ?? null))
      .catch(() => setSkill(null));
  }, [id, q]);
  if (!skill) return null;
  async function practise() {
    if (!skill) return;
    setBusy(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: skill.skill_id, count: 10, exam }, newKey("next-skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("home.startFailed"));
      setBusy(false);
    }
  }
  return (
    <Card className="flex flex-col gap-3">
      <p className="eyebrow text-primary">{t("home.workNext")}</p>
      <h2 className="font-display text-3xl leading-[0.95]">{skill.name}</h2>
      <p className="text-sm text-muted-foreground">
        {skill.domain} · {t(`home.level.${skill.level === "not_started" ? "notStarted" : skill.level}`)}
        {skill.answered > 0 ? ` · ${t("home.answered", { n: skill.answered })}` : ""}
      </p>
      <ErrorNote message={error} />
      <div className="grid gap-2 sm:grid-cols-2">
        <Button onClick={practise} disabled={busy}>{busy ? t("home.starting") : t("home.practise10")}</Button>
        {skill.lesson_id && (
          <a href={`/app/s/${id}/lessons/${skill.lesson_id}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            {skill.videos ? t(skill.videos === 1 ? "home.lessonAndVideo" : "home.lessonAndVideos", { n: skill.videos }) : t("home.openLesson")}
          </a>
        )}
      </div>
      <a href={`/app/s/${id}/skills`} className="text-sm font-semibold text-primary underline">{t("home.openSkillMap")}</a>
    </Card>
  );
}
