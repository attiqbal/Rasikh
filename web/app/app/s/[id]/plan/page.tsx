"use client";

import { use, useCallback, useEffect, useState } from "react";
import { ApiError, get, post, put, type MockTrend, type PlanDay, type PlanState, type PlanSummary, type PlanTask } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";
import { examQuery } from "@/lib/courses";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

/** Whole days from today to a date (YYYY-MM-DD); null once it has passed. */
function daysTo(date: string): number | null {
  const days = Math.round((new Date(`${date}T00:00:00`).getTime() - new Date().setHours(0, 0, 0, 0)) / 86_400_000);
  return days >= 0 ? days : null;
}

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

// Where each kind of task is done. The resources are free; the plan only puts them in order.
// `course` is "?course=gre" for a course other than the SAT, so the page opens on the right one.
function taskLink(id: string, t: PlanTask, course: string, latestMock: string | null): string | null {
  switch (t.type) {
    case "practice":
      return `/app/s/${id}/practice${course}`;
    case "unit_check":
      return `/app/s/${id}/practice${course}#unit-checks`;
    case "focus":
      return `/app/s/${id}/skills${course}`;
    case "reading":
      return t.skill_id ? `/app/s/${id}/lessons/LESSON-${t.skill_id}` : `/app/s/${id}/lessons${course}`;
    case "essay":
      return `/app/s/${id}/writing`;
    case "flashcards":
      return `/app/s/${id}/cards${course}`;
    case "spot_trap":
      return `/app/s/${id}/spot`;
    case "mock":
      return `/app/s/${id}/mock${course}`;
    case "mock_review":
      // The review is of the latest finished mock, so open its report; with none yet, the Mock tab.
      return latestMock ? `/app/exam/${latestMock}/report` : `/app/s/${id}/mock${course}`;
    case "video": {
      // A video lives on its skill's lesson; the getting-started videos are in the Mock tab's
      // guide to the digital SAT.
      const skill = t.ref?.split("_")[0];
      if (!t.ref || !skill) return `/app/s/${id}/lessons`;
      if (skill === "ORIENT") return `/app/s/${id}/mock/watch/${t.ref}`;
      return `/app/s/${id}/lessons/LESSON-${skill}#video-${t.ref}`;
    }
    default:
      return null;
  }
}

function Day({ id, day, label, course, latestMock, onToggle }: { id: string; day: PlanDay; label: string; course: string; latestMock: string | null; onToggle: (t: PlanTask) => void }) {
  const t = useT();
  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="font-display text-2xl leading-[0.95]">{label}</h2>
        <span className="text-sm text-muted-foreground">{t("plan.dayAbout", { n: day.day, min: day.minutes })}</span>
      </div>
      {day.tasks.length === 0 && <p className="text-muted-foreground">{t("plan.rest")}</p>}
      <ul className="flex flex-col gap-2">
        {day.tasks.map((task) => {
          const href = taskLink(id, task, course, latestMock);
          return (
            <li key={task.key} className="flex items-start gap-3 rounded-md border border-border bg-card px-3 py-2">
              <input
                type="checkbox"
                className="mt-1 size-5 shrink-0"
                checked={task.done}
                onChange={() => onToggle(task)}
                aria-label={t("plan.markDone", { title: task.title })}
              />
              <div className="flex flex-col">
                <span className={task.done ? "text-muted-foreground line-through" : "font-semibold"}>{task.title}</span>
                {task.skills && (
                  <span className="text-sm text-muted-foreground">{task.skills.map((s) => s.name).join(t("tracker.listJoin"))}</span>
                )}
                <span className="text-sm text-muted-foreground">
                  {t("common.minutes", { n: task.minutes })}
                  {href && (
                    <>
                      {" · "}
                      <a href={href} className="text-primary underline">{t("plan.open")}</a>
                    </>
                  )}
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

export default function StudyPlan({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const course = useCourse();
  const [state, setState] = useState<PlanState | null>(null);
  const [plans, setPlans] = useState<PlanSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [testDate, setTestDate] = useState("");
  const [latestMock, setLatestMock] = useState<string | null>(null);
  const url = `/students/${id}/study-plan`;
  // Every call names the course, so a student on two courses has a plan for each.
  const exam = examQuery(course.exam, "&");
  const q = `?tz=${encodeURIComponent(tz())}${exam}`;
  const courseParam = course.isSat ? "" : `?course=${course.exam}`;

  const load = useCallback(async () => {
    try {
      const s = await get<PlanState>(`${url}${q}`);
      setState(s);
      if (!s.enrolled) setPlans((await get<{ plans: PlanSummary[] }>(`/study-plans${examQuery(course.exam)}`)).plans);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("plan.loadFailed"));
    }
  }, [url, q, course.exam, t]);
  useEffect(() => {
    void load();
  }, [load]);
  // The newest finished mock that counts: where a "review your mock" task should lead.
  useEffect(() => {
    get<MockTrend>(`/students/${id}/exams/history?exam=${encodeURIComponent(course.exam)}`)
      .then((h) => setLatestMock([...h.mocks].reverse().find((m) => !m.incomplete)?.id ?? null))
      .catch(() => undefined);
  }, [id, course.exam]);

  async function act(fn: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("plan.wrong"));
      // The message shows at the top of the page; on a phone the button pressed is far below it.
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    setBusy(false);
  }
  const toggle = (task: PlanTask) => act(() => put(`${url}/tasks/${task.key}${examQuery(course.exam)}`, { done: !task.done }));
  const start = (planId: string) => act(() => post(`${url}${q}`, { plan_id: planId, exam: course.exam, ...(testDate ? { test_date: testDate } : {}) }));
  const end = () => {
    // Ending cannot be undone from here: the ticked tasks and the schedule go with it.
    if (!window.confirm(t("plan.confirmEnd"))) return;
    return act(() => post(`${url}/end${examQuery(course.exam)}`));
  };

  if (!state) return error ? <ErrorNote message={error} /> : <p>{t("common.loading")}</p>;

  if (!state.enrolled) {
    return (
      <div className="flex flex-col gap-5">
        <PageTitle back={{ label: t("nav.home"), href: `/app/s/${id}` }} title={t("plan.title")} eyebrow={course.enrolled.length > 1 || !course.isSat ? course.name : undefined}>
          {t("plan.intro")}
        </PageTitle>
        <ErrorNote message={error} />
        {error?.includes("paid package") && (
          <p className="text-sm">
            {richT(t("plan.paid"), {
              voucher: <a href="/app/packages" className="font-medium text-primary underline underline-offset-4">{t("plan.voucher")}</a>,
              packages: <a href="/packages" className="font-medium text-primary underline underline-offset-4">{t("plan.packages")}</a>,
            })}
          </p>
        )}
        {plans.length === 0 && <Card>{t("plan.reviewing")}</Card>}
        {plans.length > 0 && (
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-semibold">{t("plan.testDate")}</span>
            <input type="date" value={testDate} onChange={(e) => setTestDate(e.target.value)} className="min-h-11 max-w-xs rounded-sm border border-border bg-background px-3 text-base" />
            <span className="text-muted-foreground">{t("plan.testDateHelp")}</span>
          </label>
        )}
        {plans.map((p) => (
          <Card key={p.plan_id} className="flex flex-col gap-2">
            <h2 className="font-display text-2xl leading-[0.95]">
              {p.title}
              {p.unreviewed && <span className="ms-2 text-xs font-normal text-muted-foreground">{t("trapGuide.draft")}</span>}
            </h2>
            <p className="text-sm">{p.summary}</p>
            <p className="text-sm text-muted-foreground">{p.best_for}</p>
            <p className="text-sm text-muted-foreground">
              {[
                t("plan.studyDays", { n: p.study_days }),
                ...(p.videos > 0 ? [t("path.videosN", { n: p.videos })] : []),
                t("plan.practiceQs", { n: p.practice_questions }),
                t("plan.fullMocks", { n: p.mocks }),
              ].join(" · ")}
            </p>
            <Button onClick={() => start(p.plan_id)} disabled={busy}>{t("plan.start")}</Button>
          </Card>
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: t("nav.home"), href: `/app/s/${id}` }} title={state.title} />
      <ErrorNote message={error ?? state.error ?? null} />
      {!state.error && (
        <>
          <Card className="flex flex-col gap-2">
            <p className="font-semibold">
              {state.status === "not_started" && t("plan.startsOn", { date: state.start_date })}
              {state.status === "in_progress" && t("plan.dayOf", { n: state.day, total: state.days })}
              {state.status === "finished" && t("plan.finished")}
              {state.test_date && daysTo(state.test_date) !== null && ` · ${t("plan.daysToExam", { n: daysTo(state.test_date)! })}`}
            </p>
            <div className="h-3 w-full overflow-hidden rounded-full bg-muted" role="progressbar" aria-label={t("plan.progress")} aria-valuenow={state.progress.percent} aria-valuemin={0} aria-valuemax={100}>
              <div className="h-full bg-primary" style={{ width: `${state.progress.percent}%` }} />
            </div>
            <p className="text-sm text-muted-foreground">
              {t("plan.tasksDone", { done: state.progress.done, total: state.progress.total })}
              {state.progress.overdue > 0 && ` · ${t("plan.toCatchUp", { n: state.progress.overdue })}`}
            </p>
          </Card>
          {state.today && <Day id={id} day={state.today} label={t("cards.today")} course={courseParam} latestMock={latestMock} onToggle={toggle} />}
          {state.catch_up && <Day id={id} day={state.catch_up} label={t("plan.catchUp")} course={courseParam} latestMock={latestMock} onToggle={toggle} />}
        </>
      )}
      <Button variant="ghost" onClick={end} disabled={busy}>{t("plan.end")}</Button>
    </div>
  );
}
