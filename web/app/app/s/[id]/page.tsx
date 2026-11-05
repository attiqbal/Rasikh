"use client";

import { use, useEffect, useState, type ReactNode } from "react";
import { CalendarCheck, Check, Layers, PlayCircle, ShieldAlert, Target, Timer } from "lucide-react";
import { ApiError, get, newKey, post, type PlanState, type PracticeSet, type SkillMap, type SkillRow } from "@/lib/api";
import { useMe } from "@/lib/session";
import { DailyCard } from "@/components/streak";
import { IconTiles } from "@/components/icon-tiles";
import { LiveExam } from "@/components/live-exam";
import { Button, Card, ErrorNote } from "@/components/ui";

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

// Today: the student's home. What to do now (a running mock, the daily set, today's plan tasks,
// the next skill), then a door into every part of the app.
export default function Today({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me } = useMe();
  const student = me.students.find((s) => s.id === id);
  if (!student) return <p>Student not found.</p>;
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow text-muted-foreground">Today</p>
          <h1 className="font-display text-6xl uppercase leading-[0.85] tracking-[-0.04em]">{student.nickname}</h1>
        </div>
        <IconTiles size="sm" className="!justify-start" />
      </div>
      <LiveExam studentId={id} />
      <DailyCard studentId={id} />
      <PlanToday id={id} />
      <NextSkill id={id} />
      <section aria-labelledby="everything" className="flex flex-col gap-3">
        <h2 id="everything" className="font-display text-2xl leading-[0.95]">Everything</h2>
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <Door href={`/app/s/${id}/lessons`} icon={<PlayCircle />} title="Lessons and videos" body="A lesson for every skill" />
          <Door href={`/app/s/${id}/practice`} icon={<Target />} title="Practice" body="Quick sets by section" />
          <Door href={`/app/s/${id}/skills`} icon={<Layers />} title="Skill map" body="See what needs work" />
          <Door href={`/app/s/${id}/cards`} icon={<Check />} title="Flashcards" body="Your misses, spaced out" />
          <Door href={`/app/s/${id}/traps`} icon={<ShieldAlert />} title="My traps" body="Tricky answers that catch you" />
          <Door href={`/app/s/${id}/mock`} icon={<Timer />} title="Mock exam" body="Full test, timed" />
        </ul>
      </section>
      <p className="text-center text-sm text-muted-foreground">
        Progress for parents, and settings such as the AI tutor, are under{" "}
        <a href="/app" className="font-semibold text-primary underline">{me.account_type === "parent" ? "Your family" : "Account and settings"}</a>.
      </p>
    </div>
  );
}

function Door({ href, icon, title, body }: { href: string; icon: ReactNode; title: string; body: string }) {
  return (
    <li>
      <a href={href} className="flex h-full flex-col gap-2 rounded-lg border-2 border-transparent bg-card p-4 hover:border-primary">
        <span aria-hidden className="grid size-10 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-5">{icon}</span>
        <span className="font-semibold leading-tight text-heading">{title}</span>
        <span className="text-sm text-muted-foreground">{body}</span>
      </a>
    </li>
  );
}

/** Today's tasks from the study plan, or an invitation to pick one. Hidden if plans are off. */
function PlanToday({ id }: { id: string }) {
  const [state, setState] = useState<PlanState | null>(null);
  useEffect(() => {
    get<PlanState>(`/students/${id}/study-plan?tz=${encodeURIComponent(tz())}`)
      .then(setState)
      .catch(() => setState(null));
  }, [id]);
  if (!state) return null;
  if (!state.enrolled) {
    return (
      <Card className="flex flex-col gap-3">
        <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]">
          <CalendarCheck aria-hidden className="size-6 text-primary" /> No study plan yet
        </h2>
        <p className="text-sm text-muted-foreground">
          Sprint (30 days), Prep (3 months) or Mastery (6 months): a course that tells you exactly what to do each day.
        </p>
        <a href={`/app/s/${id}/plan`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
          Choose a plan
        </a>
      </Card>
    );
  }
  if (state.error) return null;
  const tasks = state.today?.tasks ?? [];
  const done = tasks.filter((t) => t.done).length;
  return (
    <Card className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]">
          <CalendarCheck aria-hidden className="size-6 text-primary" /> Your plan today
        </h2>
        {state.status === "in_progress" && <span className="text-sm text-muted-foreground">Day {state.day} of {state.days}</span>}
      </div>
      {state.status === "not_started" && <p className="text-sm">{state.title} starts on {state.start_date}.</p>}
      {state.status === "finished" && <p className="text-sm">Plan finished. Well done!</p>}
      {state.status === "in_progress" && tasks.length === 0 && <p className="text-sm text-muted-foreground">Rest day. See you tomorrow.</p>}
      {tasks.length > 0 && (
        <>
          <ul className="flex flex-col gap-1.5">
            {tasks.slice(0, 4).map((t) => (
              <li key={t.key} className="flex items-center gap-2 text-sm">
                <span aria-hidden className={`grid size-5 shrink-0 place-items-center rounded-full border ${t.done ? "border-primary bg-primary text-primary-foreground" : "border-border"}`}>
                  {t.done && <Check className="size-3" strokeWidth={3} />}
                </span>
                <span className={t.done ? "text-muted-foreground line-through" : ""}>{t.title}</span>
                <span className="ml-auto shrink-0 text-muted-foreground">{t.minutes} min</span>
              </li>
            ))}
          </ul>
          {tasks.length > 4 && <p className="text-sm text-muted-foreground">and {tasks.length - 4} more</p>}
          <p className="text-sm text-muted-foreground">{done} of {tasks.length} done{state.progress.overdue > 0 ? ` · ${state.progress.overdue} to catch up` : ""}</p>
        </>
      )}
      <a href={`/app/s/${id}/plan`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
        Open today&apos;s plan
      </a>
    </Card>
  );
}

const LEVEL: Record<SkillRow["level"], string> = {
  not_started: "Not started yet",
  building: "Building",
  solid: "Solid",
  mastered: "Mastered",
};

/** The skill-map pick: practise it now or read its lesson first. */
function NextSkill({ id }: { id: string }) {
  const [skill, setSkill] = useState<SkillRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills`)
      .then((m) => setSkill(m.skills.find((s) => s.skill_id === m.focus) ?? null))
      .catch(() => setSkill(null));
  }, [id]);
  if (!skill) return null;
  async function practise() {
    if (!skill) return;
    setBusy(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: skill.skill_id, count: 10 }, newKey("next-skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start practice.");
      setBusy(false);
    }
  }
  return (
    <Card className="flex flex-col gap-3">
      <p className="eyebrow text-primary">Work on this next</p>
      <h2 className="font-display text-3xl leading-[0.95]">{skill.name}</h2>
      <p className="text-sm text-muted-foreground">
        {skill.domain} · {LEVEL[skill.level]}
        {skill.answered > 0 ? ` · ${skill.answered} answered` : ""}
      </p>
      <ErrorNote message={error} />
      <div className="grid gap-2 sm:grid-cols-2">
        <Button onClick={practise} disabled={busy}>{busy ? "Starting…" : "Practise 10 questions"}</Button>
        {skill.lesson_id && (
          <a href={`/app/s/${id}/lessons/${skill.lesson_id}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            Open the lesson{skill.videos ? ` and ${skill.videos} videos` : ""}
          </a>
        )}
      </div>
      <a href={`/app/s/${id}/skills`} className="text-sm font-semibold text-primary underline">Open skill map</a>
    </Card>
  );
}
