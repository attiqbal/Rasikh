"use client";

import { sectionName } from "@/lib/sections";
import { useEffect, useState } from "react";
import { ApiError, get, post, type CurrentExam, type ExamState } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";


/** A mock the student left part-way: resume it or end it. Renders nothing when none is running. */
export function LiveExam({ studentId }: { studentId: string }) {
  const [exam, setExam] = useState<CurrentExam | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    get<{ exam: CurrentExam | null }>(`/students/${studentId}/exams/current`)
      .then((r) => setExam(r.exam))
      .catch(() => setExam(null));
  }, [studentId]);
  if (!exam) return null;

  async function end() {
    if (!exam || !window.confirm("End this test for good? It will not be scored or count toward your progress.")) return;
    setBusy(true);
    setError(null);
    try {
      await post<ExamState>(`/exams/${exam.id}/abandon`);
      setExam(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not end the test.");
    }
    setBusy(false);
  }

  const ends = exam.module?.deadline_at ?? exam.break_deadline_at;
  const offset = new Date(exam.server_now).getTime() - Date.now();
  const mins = ends ? Math.max(0, Math.ceil((new Date(ends).getTime() - (Date.now() + offset)) / 60000)) : null;
  const where = exam.module ? `${sectionName(exam.module.section)}${exam.module.module_no > 1 ? `, Module ${exam.module.module_no}` : ""}` : "On the break";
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
      <ErrorNote message={error} />
      <a href={`/app/exam/${exam.id}`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        Resume
      </a>
      <Button variant="ghost" onClick={end} disabled={busy}>End this test</Button>
    </Card>
  );
}
