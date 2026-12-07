"use client";

import { use, useEffect, useState, type ReactNode } from "react";
import { Check, ClipboardCheck, Crosshair, Gauge, Layers, PenLine, ShieldAlert, Timer } from "lucide-react";
import { ApiError, get, newKey, post, type PracticeSet, type SkillRow } from "@/lib/api";
import { skillName } from "@/lib/catalogue";
import { hasEssay, practiceSections, unitCheckSubjects } from "@/lib/courses";
import { unitCheckSize } from "@/lib/learning-path";
import { LEVEL_OPTIONS, type Level } from "@/lib/practice-level";
import { useCourse } from "@/components/course";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { PaceChip, PracticeFrame, paceLine, usePace, useTimedSet, useUnitCheck } from "@/components/learn-tracker";

// The Practice hub is about speed and accuracy: timed sets at test pace, the skills where you
// are slowest, unit checks, and doors to flashcards and trap drills. Concepts live on Learn;
// how the test works lives on Mock.
export default function PracticeHub({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const course = useCourse();
  const sections = [{ value: "", label: "Mixed" }, ...practiceSections(course.exam)];
  const [section, setSection] = useState("");
  const [skill, setSkill] = useState("");
  const [level, setLevel] = useState<Level | "">("");
  const [count, setCount] = useState(10);
  const [timed, setTimed] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [due, setDue] = useState<number | null>(null);
  const { pace, skills } = usePace(id);
  const drill = useTimedSet(id);
  const unitCheck = useUnitCheck(id);
  const checks = unitCheckSubjects(course.exam);

  useEffect(() => {
    // Due now: misses (from practice and mocks) plus cards due in the study decks.
    Promise.all([
      get<{ cards: unknown[] }>(`/students/${id}/flashcards/due`).then((r) => r.cards.length).catch(() => 0),
      get<{ totals: { due: number } }>(`/students/${id}/decks${course.q}`).then((r) => r.totals.due).catch(() => 0),
    ]).then(([misses, decks]) => setDue(misses + decks));
  }, [id, course.q]);

  async function start(body: Record<string, unknown>, scope: string) {
    setBusy(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { exam: course.exam, ...body }, newKey(scope));
      window.location.href = `/app/practice/${set.id}`;
    } catch (err) {
      if (err instanceof ApiError && err.code === "exam_running") {
        window.location.href = `/app/exam/${(err.detail as { id: string }).id}`;
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not start practice.");
      setBusy(false);
    }
  }

  const target = (sec: string) => pace?.targets[sec] ?? (sec === "math" ? 95 : 71);
  // Skills to speed up: timed at least 3 times and over the test pace, slowest (relative) first.
  const slow = (skills?.skills ?? [])
    .map((s) => ({ s, p: pace?.skills[s.skill_id] }))
    .filter((x): x is { s: SkillRow; p: { timed: number; median_seconds: number; correct: number } } =>
      !!x.p && x.p.timed >= 3 && x.p.median_seconds !== null && x.p.median_seconds > target(x.s.section))
    .sort((a, b) => b.p.median_seconds / target(b.s.section) - a.p.median_seconds / target(a.s.section))
    .slice(0, 3);
  const focus = skills?.skills.find((s) => s.skill_id === skills.focus) ?? null;
  // The builder's skill list follows the section chosen; a skill from another section is dropped.
  // An essay skill has no question sets (the essay page covers it), so it is not offered here.
  const skillChoices = (skills?.skills ?? []).filter((s) => s.questions > 0 && (!section || s.section === section));
  const chosenSkill = skillChoices.some((s) => s.skill_id === skill) ? skill : "";

  return (
    <PracticeFrame studentId={id}>
      <div className="flex flex-col gap-6">
        <PageTitle title="Practice">
          Timed sets at test pace. Every answer is explained and every miss becomes a flashcard.
        </PageTitle>
        <nav aria-label="Practice tools">
          <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Tool href={`/app/s/${id}/skills`} icon={<Layers />} title="Skill map" body="Level and pace" />
            <Tool
              href={`/app/s/${id}/cards`}
              icon={<Check />}
              title="Flashcards"
              body={due ? `${due} due now` : "Words, formulas, traps"}
              badge={due ?? 0}
            />
            {hasEssay(course.exam) && <Tool href={`/app/s/${id}/writing`} icon={<PenLine />} title="Essay practice" body="30 minutes, 20 prompts" />}
            {/* The trap guide and its game are written for the SAT's question types. */}
            {course.isSat && <Tool href={`/app/s/${id}/traps`} icon={<ShieldAlert />} title="My traps" body="Your trip-ups" />}
            {course.isSat && <Tool href={`/app/s/${id}/spot`} icon={<Crosshair />} title="Spot the trap" body="Quick game" />}
          </ul>
        </nav>
        <ErrorNote message={error ?? drill.error ?? unitCheck.error} />

        <Card className="flex flex-col gap-4">
          <div className="flex items-center gap-3">
            <span aria-hidden className="grid size-11 place-items-center rounded-full bg-primary text-primary-foreground"><Timer className="size-5" /></span>
            <h2 className="font-display text-2xl leading-[0.95]">Quick set</h2>
            <p className="ms-auto text-xs text-muted-foreground">Build your own</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Section</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={section} onChange={(e) => setSection(e.target.value)}>
                {sections.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Skill</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={chosenSkill} onChange={(e) => setSkill(e.target.value)}>
                <option value="">Any skill</option>
                {skillChoices.map((s) => (
                  <option key={s.skill_id} value={s.skill_id}>{s.name}</option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Level</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={level} onChange={(e) => setLevel(e.target.value as Level | "")}>
                {LEVEL_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Questions</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={count} onChange={(e) => setCount(Number(e.target.value))}>
                {[5, 10, 15, 20].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </label>
          </div>
          <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-full border border-hairline px-4">
            <input type="checkbox" checked={timed} onChange={(e) => setTimed(e.target.checked)} className="size-5" />
            <span className="flex-1 text-sm">
              <span className="font-semibold text-heading">Timed at test pace</span>
              <span className="block text-xs text-muted-foreground">
                A clock on each question: {paceLine(course.path, pace?.targets)}.
              </span>
            </span>
          </label>
          <Button onClick={() => start({ count, ...(section ? { section } : {}), ...(chosenSkill ? { skill_id: chosenSkill } : {}), ...(level ? { level } : {}), ...(timed ? { timed: true } : {}) }, "practice")} disabled={busy}>
            {timed ? "Start timed practice" : "Start practice"}
          </Button>
        </Card>

        <section aria-labelledby="speed-up" className="flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <Gauge aria-hidden className="size-6 text-primary" />
            <h2 id="speed-up" className="font-display text-3xl">Speed up here</h2>
          </div>
          {slow.length ? (
            <ul className="grid gap-2">
              {slow.map(({ s, p }) => (
                <li key={s.skill_id}>
                  <button
                    onClick={() => drill.start(s.skill_id, { skill_id: s.skill_id })}
                    disabled={drill.busy !== null}
                    className="flex min-h-14 w-full items-center gap-3 rounded-[var(--radius-md)] bg-card px-4 py-2 text-start ring-2 ring-transparent hover:ring-primary disabled:opacity-50"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block font-semibold text-heading">{drill.busy === s.skill_id ? "Starting…" : s.name}</span>
                      <span className="block text-xs text-muted-foreground">
                        {p.median_seconds} s a question against {target(s.section)} s · {p.correct} of {p.timed} right recently
                      </span>
                    </span>
                    <PaceChip seconds={p.median_seconds} target={target(s.section)} />
                    <span className="text-xs font-semibold text-primary">Timed set</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="rounded-[var(--radius-md)] bg-card px-4 py-3 text-sm text-muted-foreground">
              Answer a few timed sets and your slowest skills show up here, each with a timed drill. Your pace for every skill is in the side panel.
            </p>
          )}
          {focus && (
            <Card className="flex flex-col gap-3 border-2 border-primary">
              <p className="eyebrow text-primary">Practise this next</p>
              <h3 className="font-display text-2xl leading-[0.95]">{focus.name}</h3>
              <p className="text-sm text-muted-foreground">Picked from your skill map: the skill where practice should help most right now.</p>
              <div className="grid gap-2 sm:grid-cols-2">
                <Button onClick={() => drill.start(focus.skill_id, { skill_id: focus.skill_id })} disabled={drill.busy !== null}>Timed set of 10</Button>
                {focus.lesson_id && (
                  <a href={`/app/s/${id}/lessons/${focus.lesson_id}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
                    Revise the concept first
                  </a>
                )}
              </div>
            </Card>
          )}
        </section>

        {checks.length > 0 && <section aria-labelledby="unit-checks" className="flex flex-col gap-3">
          <h2 id="unit-checks" className="font-display text-3xl">Unit checks</h2>
          <p className="text-sm text-muted-foreground">A mixed set across one unit of topics, to see what has stuck.</p>
          {checks.map((s) => (
            <div key={s.id} className="flex flex-col gap-2">
              <p className="eyebrow text-primary">{s.name}</p>
              <ul className="grid gap-2 sm:grid-cols-2">
                {s.units.map((u) => (
                  <li key={u.id}>
                    <button
                      onClick={() => unitCheck.start(u.id)}
                      disabled={unitCheck.busy !== null}
                      className="flex h-full min-h-16 w-full items-center gap-3 rounded-[var(--radius-md)] bg-card px-4 py-3 text-start ring-2 ring-transparent hover:ring-primary disabled:opacity-50"
                    >
                      <ClipboardCheck aria-hidden className="size-6 shrink-0 text-primary" />
                      <span className="min-w-0 flex-1">
                        <span className="block font-semibold text-heading">{unitCheck.busy === u.id ? "Starting…" : u.title}</span>
                        <span className="block text-xs text-muted-foreground">
                          {unitCheckSize(u.skills.length)} questions · {u.skills.slice(0, 2).map(skillName).join(", ")}{u.skills.length > 2 ? "…" : ""}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>}

      </div>
    </PracticeFrame>
  );
}

/** A compact door to one practice tool: one tap from the top of the hub. */
function Tool({ href, icon, title, body, badge = 0 }: { href: string; icon: ReactNode; title: string; body: string; badge?: number }) {
  return (
    <li>
      <a href={href} className="flex h-full min-h-16 items-center gap-3 rounded-[var(--radius-md)] bg-card px-3 py-2 ring-2 ring-transparent hover:ring-primary">
        <span aria-hidden className="relative grid size-10 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-5">
          {icon}
          {badge > 0 && <span className="absolute -end-1 -top-1 grid min-w-5 place-items-center rounded-full bg-heading px-1 text-[10px] font-bold text-background">{badge}</span>}
        </span>
        <span className="min-w-0">
          <span className="block font-semibold leading-tight text-heading">{title}</span>
          <span className="block truncate text-xs text-muted-foreground">{body}</span>
        </span>
      </a>
    </li>
  );
}
