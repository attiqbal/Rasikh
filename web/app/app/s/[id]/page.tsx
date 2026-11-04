"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, newKey, post, put, type CurrentExam, type ExamState, type PracticeSet } from "@/lib/api";
import { useMe } from "@/lib/session";
import { DailyCard } from "@/components/streak";
import { IconTiles } from "@/components/icon-tiles";
import { Button, Card, ErrorNote } from "@/components/ui";

const SKILL_OPTIONS = [
  { value: "", label: "Mixed" },
  { value: "reading_writing", label: "Reading and Writing" },
  { value: "math", label: "Math" },
];

export default function StudentHome({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me, reload } = useMe();
  const student = me.students.find((s) => s.id === id);
  const [section, setSection] = useState("");
  const [count, setCount] = useState(10);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState<CurrentExam | null>(null);
  useEffect(() => {
    get<{ exam: CurrentExam | null }>(`/students/${id}/exams/current`)
      .then((r) => setLive(r.exam))
      .catch(() => setLive(null));
  }, [id]);
  if (!student) return <p>Student not found.</p>;

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (err) {
      if (err instanceof ApiError && err.code === "exam_running") {
        const running = (err.detail as { id: string }).id;
        window.location.href = `/app/exam/${running}`;
        return;
      }
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
      setBusy(false);
    }
  }
  const startPractice = () =>
    run(async () => {
      const body: Record<string, unknown> = { count };
      if (section) body.section = section;
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, body, newKey("practice"));
      window.location.href = `/app/practice/${set.id}`;
    });
  const startExam = (mode: "mock" | "practice") =>
    run(async () => {
      const exam = await post<ExamState>(`/students/${id}/exams`, { mode }, newKey("exam"));
      window.location.href = `/app/exam/${exam.id}`;
    });
  const endLive = () =>
    run(async () => {
      if (!live || !window.confirm("End this test for good? It will not be scored or count toward your progress.")) {
        setBusy(false);
        return;
      }
      await post<ExamState>(`/exams/${live.id}/abandon`);
      setLive(null);
      setBusy(false);
    });
  async function toggleTutor(granted: boolean) {
    setError(null);
    try {
      await put(`/students/${id}/consents/ai_tutor`, { granted });
      await reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change that setting.");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="font-display text-6xl uppercase leading-[0.85] tracking-[-0.04em]">{student.nickname}</h1>
        <IconTiles size="sm" className="!justify-start" />
      </div>
      <ErrorNote message={error} />
      {live && <LiveExam exam={live} busy={busy} onEnd={endLive} />}
      <DailyCard studentId={id} />
      <Card className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">Practice</h2>
        <p className="text-sm text-muted-foreground">Short sets with an explanation after each answer.</p>
        <label className="block">
          <span className="mb-1 block text-sm font-medium">Section</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={section} onChange={(e) => setSection(e.target.value)}>
            {SKILL_OPTIONS.map((o) => (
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
        <Button onClick={startPractice} disabled={busy}>Start practice</Button>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Full mock exam</h2>
        <p className="text-sm text-muted-foreground">
          About 2 hours 15 minutes with a 10-minute break. Best on a laptop or tablet. The clock
          is kept by our server and keeps running if you close the tab.
        </p>
        <Button onClick={() => startExam("mock")} disabled={busy}>Start a mock exam</Button>
        <Button variant="ghost" onClick={() => startExam("practice")} disabled={busy}>
          Start in practice mode (breaks can be skipped)
        </Button>
        <p className="text-sm text-muted-foreground">Examutor simulation; not an official SAT score.</p>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Study plan</h2>
        <p className="text-sm text-muted-foreground">
          Sprint (30 days), Prep (3 months) or Mastery (6 months): a course that tells you exactly what to do each day.
        </p>
        <a href={`/app/s/${id}/plan`} className="inline-flex min-h-11 items-center justify-center rounded-full border border-border bg-card px-5 font-semibold">
          Open study plan
        </a>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Lessons</h2>
        <p className="text-sm text-muted-foreground">
          Short lessons with worked examples and a real question to try along the way.
        </p>
        <a href={`/app/s/${id}/lessons`} className="inline-flex min-h-11 items-center justify-center rounded-full border border-border bg-card px-5 font-semibold">
          Open lessons
        </a>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Skill map</h2>
        <p className="text-sm text-muted-foreground">
          See which skills are solid and which need work, then practise one in a tap.
        </p>
        <a href={`/app/s/${id}/skills`} className="inline-flex min-h-11 items-center justify-center rounded-full border border-border bg-card px-5 font-semibold">
          Open skill map
        </a>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Traps and pitfalls</h2>
        <p className="text-sm text-muted-foreground">
          See which tricky answers catch {student.nickname} most, learn the check for each, and
          play Spot the trap.
        </p>
        <a href={`/app/s/${id}/traps`} className="inline-flex min-h-11 items-center justify-center rounded-full border border-border bg-card px-5 font-semibold">
          Open my traps
        </a>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Flashcards</h2>
        <p className="text-sm text-muted-foreground">
          Questions {student.nickname} missed, spaced out so they stick.
        </p>
        <a href={`/app/s/${id}/cards`} className="inline-flex min-h-11 items-center justify-center rounded-full border border-border bg-card px-5 font-semibold">
          Review flashcards
        </a>
      </Card>
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">AI tutor</h2>
        <p className="text-sm text-muted-foreground">
          A separate choice for the parent or guardian. When on, {student.nickname} can ask for
          hints and explanations on practice questions. It is never available during a mock
          exam, and it is part of a paid add-on.
        </p>
        <label className="flex items-center gap-3">
          <input type="checkbox" className="size-5" checked={student.consents.ai_tutor} onChange={(e) => toggleTutor(e.target.checked)} />
          <span>Allow the AI tutor for {student.nickname}</span>
        </label>
      </Card>
    </div>
  );
}

const SECTION = { reading_writing: "Reading and Writing", math: "Math" } as const;

function LiveExam({ exam, busy, onEnd }: { exam: CurrentExam; busy: boolean; onEnd: () => void }) {
  const ends = exam.module?.deadline_at ?? exam.break_deadline_at;
  const offset = new Date(exam.server_now).getTime() - Date.now();
  const mins = ends ? Math.max(0, Math.ceil((new Date(ends).getTime() - (Date.now() + offset)) / 60000)) : null;
  const where = exam.module ? `${SECTION[exam.module.section]}, Module ${exam.module.module_no}` : "On the break";
  return (
    <Card className="flex flex-col gap-3 border-2 border-primary">
      <h2 className="font-display text-2xl leading-[0.95]">
        {exam.mode === "mock" ? "Mock exam in progress" : "Practice exam in progress"}
      </h2>
      <p className="text-sm">
        {where}
        {mins !== null ? `: about ${mins} minute${mins === 1 ? "" : "s"} left on the clock.` : "."} The timer kept
        running while you were away.
      </p>
      <a href={`/app/exam/${exam.id}`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        Resume
      </a>
      <Button variant="ghost" onClick={onEnd} disabled={busy}>End this test</Button>
    </Card>
  );
}
