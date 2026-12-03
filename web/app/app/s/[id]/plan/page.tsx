"use client";

import { use, useCallback, useEffect, useState } from "react";
import { ApiError, get, post, put, type PlanDay, type PlanState, type PlanSummary, type PlanTask } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";
import { examQuery } from "@/lib/courses";

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

// Where each kind of task is done. The resources are free; the plan only puts them in order.
// `course` is "?course=gre" for a course other than the SAT, so the page opens on the right one.
function taskLink(id: string, t: PlanTask, course: string): string | null {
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
    case "mock_review":
      return `/app/s/${id}/mock${course}`;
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

function Day({ id, day, label, course, onToggle }: { id: string; day: PlanDay; label: string; course: string; onToggle: (t: PlanTask) => void }) {
  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="font-display text-2xl leading-[0.95]">{label}</h2>
        <span className="text-sm text-muted-foreground">Day {day.day} · about {day.minutes} min</span>
      </div>
      {day.tasks.length === 0 && <p className="text-muted-foreground">Rest day. See you tomorrow.</p>}
      <ul className="flex flex-col gap-2">
        {day.tasks.map((t) => {
          const href = taskLink(id, t, course);
          return (
            <li key={t.key} className="flex items-start gap-3 rounded-md border border-border bg-card px-3 py-2">
              <input
                type="checkbox"
                className="mt-1 size-5 shrink-0"
                checked={t.done}
                onChange={() => onToggle(t)}
                aria-label={`Mark "${t.title}" as done`}
              />
              <div className="flex flex-col">
                <span className={t.done ? "text-muted-foreground line-through" : "font-semibold"}>{t.title}</span>
                {t.skills && (
                  <span className="text-sm text-muted-foreground">{t.skills.map((s) => s.name).join(", ")}</span>
                )}
                <span className="text-sm text-muted-foreground">
                  {t.minutes} min
                  {href && (
                    <>
                      {" · "}
                      <a href={href} className="text-primary underline">Open</a>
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
  const course = useCourse();
  const [state, setState] = useState<PlanState | null>(null);
  const [plans, setPlans] = useState<PlanSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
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
      setError(e instanceof ApiError ? e.message : "Could not load your plan.");
    }
  }, [url, q, course.exam]);
  useEffect(() => {
    void load();
  }, [load]);

  async function act(fn: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
      // The message shows at the top of the page; on a phone the button pressed is far below it.
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    setBusy(false);
  }
  const toggle = (t: PlanTask) => act(() => put(`${url}/tasks/${t.key}${examQuery(course.exam)}`, { done: !t.done }));
  const start = (planId: string) => act(() => post(`${url}${q}`, { plan_id: planId, exam: course.exam }));
  const end = () => {
    // Ending cannot be undone from here: the ticked tasks and the schedule go with it.
    if (!window.confirm("End this plan? Your schedule and ticked tasks will be cleared. Your practice history and skill map stay.")) return;
    return act(() => post(`${url}/end${examQuery(course.exam)}`));
  };

  if (!state) return error ? <ErrorNote message={error} /> : <p>Loading…</p>;

  if (!state.enrolled) {
    return (
      <div className="flex flex-col gap-5">
        <PageTitle back={{ label: "Home", href: `/app/s/${id}` }} title="Study plans" eyebrow={course.enrolled.length > 1 || !course.isSat ? course.name : undefined}>
          A day-by-day course built from our lessons, practice, flashcards and full mocks. Every resource stays free; a
          plan puts them in the right order and keeps you on track.
        </PageTitle>
        <ErrorNote message={error} />
        {error?.includes("paid package") && (
          <p className="text-sm">
            <a href="/app/packages" className="font-medium text-primary underline underline-offset-4">Use a voucher code</a> or{" "}
            <a href="/packages" className="font-medium text-primary underline underline-offset-4">see packages and prices</a>.
          </p>
        )}
        {plans.length === 0 && <Card>Study plans are being reviewed and will appear here soon.</Card>}
        {plans.map((p) => (
          <Card key={p.plan_id} className="flex flex-col gap-2">
            <h2 className="font-display text-2xl leading-[0.95]">
              {p.title}
              {p.unreviewed && <span className="ml-2 text-xs font-normal text-muted-foreground">draft</span>}
            </h2>
            <p className="text-sm">{p.summary}</p>
            <p className="text-sm text-muted-foreground">{p.best_for}</p>
            <p className="text-sm text-muted-foreground">
              {p.study_days} study days{p.videos > 0 ? ` · ${p.videos} videos` : ""} · {p.practice_questions} practice questions · {p.mocks} full mocks
            </p>
            <Button onClick={() => start(p.plan_id)} disabled={busy}>Start this plan</Button>
          </Card>
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: "Home", href: `/app/s/${id}` }} title={state.title} />
      <ErrorNote message={error ?? state.error ?? null} />
      {!state.error && (
        <>
          <Card className="flex flex-col gap-2">
            <p className="font-semibold">
              {state.status === "not_started" && `Starts on ${state.start_date}`}
              {state.status === "in_progress" && `Day ${state.day} of ${state.days}`}
              {state.status === "finished" && "Plan finished. Well done!"}
            </p>
            <div className="h-3 w-full overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={state.progress.percent} aria-valuemin={0} aria-valuemax={100}>
              <div className="h-full bg-primary" style={{ width: `${state.progress.percent}%` }} />
            </div>
            <p className="text-sm text-muted-foreground">
              {state.progress.done} of {state.progress.total} tasks done
              {state.progress.overdue > 0 && ` · ${state.progress.overdue} to catch up`}
            </p>
          </Card>
          {state.today && <Day id={id} day={state.today} label="Today" course={courseParam} onToggle={toggle} />}
          {state.catch_up && <Day id={id} day={state.catch_up} label="Catch up" course={courseParam} onToggle={toggle} />}
        </>
      )}
      <Button variant="ghost" onClick={end} disabled={busy}>End this plan</Button>
    </div>
  );
}
