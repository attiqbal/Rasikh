"use client";

import { sectionName } from "@/lib/sections";
import { useEffect, useState } from "react";
import { ApiError, get, post, type CurrentExam, type ExamState } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";


/** A mock the student left part-way: resume it or end it. Renders nothing when none is running. */
export function LiveExam({ studentId }: { studentId: string }) {
  const t = useT();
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
    if (!exam || !window.confirm(t("live.confirmEnd"))) return;
    setBusy(true);
    setError(null);
    try {
      await post<ExamState>(`/exams/${exam.id}/abandon`);
      setExam(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("live.endFailed"));
    }
    setBusy(false);
  }

  const ends = exam.module?.deadline_at ?? exam.break_deadline_at;
  const offset = new Date(exam.server_now).getTime() - Date.now();
  const mins = ends ? Math.max(0, Math.ceil((new Date(ends).getTime() - (Date.now() + offset)) / 60000)) : null;
  const where = exam.module
    ? exam.module.module_no > 1
      ? t("live.sectionModule", { section: sectionName(exam.module.section, t), n: exam.module.module_no })
      : sectionName(exam.module.section, t)
    : t("live.onBreak");
  return (
    <Card className="flex flex-col gap-3 border-2 border-primary">
      <h2 className="font-display text-2xl leading-[0.95]">
        {exam.mode === "mock" ? t("live.mockInProgress") : t("live.practiceInProgress")}
      </h2>
      <p className="text-sm">
        {mins === null ? t("live.where", { where }) : t(mins === 1 ? "live.whereLeftOne" : "live.whereLeft", { where, n: mins })}{" "}
        {t("live.timerKept")}
      </p>
      <ErrorNote message={error} />
      <a href={`/app/exam/${exam.id}`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        {t("live.resume")}
      </a>
      <Button variant="ghost" onClick={end} disabled={busy}>{t("live.endTest")}</Button>
    </Card>
  );
}
