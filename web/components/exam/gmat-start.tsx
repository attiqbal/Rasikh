"use client";

import { useState } from "react";
import { ArrowDown, ArrowUp } from "lucide-react";
import { ApiError, newKey, post, type ExamState } from "@/lib/api";
import { sectionName } from "@/lib/sections";
import { Button, Card, ErrorNote } from "@/components/ui";

const DEFAULT_ORDER = ["quantitative_reasoning", "verbal_reasoning", "data_insights"];
const LENGTH: Record<string, string> = {
  quantitative_reasoning: "21 questions · 45 min",
  verbal_reasoning: "23 questions · 45 min",
  data_insights: "20 questions · 45 min",
};

/** Start a GMAT mock: the test taker chooses the section order, as on the real exam. */
export function GmatStart({ studentId }: { studentId: string }) {
  const [order, setOrder] = useState(DEFAULT_ORDER);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const move = (i: number, by: number) => {
    const next = [...order];
    [next[i], next[i + by]] = [next[i + by], next[i]];
    setOrder(next);
  };
  async function start() {
    setBusy(true);
    setError(null);
    try {
      const exam = await post<ExamState>(`/students/${studentId}/exams`, { mode: "mock", exam: "gmat", section_order: order }, newKey("exam"));
      window.location.href = `/app/exam/${exam.id}`;
    } catch (err) {
      if (err instanceof ApiError && err.code === "exam_running") {
        window.location.href = `/app/exam/${(err.detail as { id: string }).id}`;
        return;
      }
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
      setBusy(false);
    }
  }
  return (
    <Card className="flex flex-col gap-4">
      <h2 className="font-display text-2xl leading-[0.95]">GMAT mock exam</h2>
      <p className="text-sm">Choose the order of the three sections. Move a section up or down.</p>
      <ol className="flex flex-col gap-2 text-sm">
        {order.map((s, i) => (
          <li key={s} className="flex items-center justify-between gap-3 rounded-md bg-muted px-4 py-2">
            <span>
              <span className="font-semibold text-heading">{i + 1}. {sectionName(s)}</span>
              <span className="block text-muted-foreground">{LENGTH[s]}</span>
            </span>
            <span className="flex gap-1">
              <button className="grid min-h-11 min-w-11 place-items-center rounded-md border border-border disabled:opacity-40" disabled={i === 0} onClick={() => move(i, -1)} aria-label={`Move ${sectionName(s)} up`}><ArrowUp aria-hidden className="size-4" /></button>
              <button className="grid min-h-11 min-w-11 place-items-center rounded-md border border-border disabled:opacity-40" disabled={i === order.length - 1} onClick={() => move(i, 1)} aria-label={`Move ${sectionName(s)} down`}><ArrowDown aria-hidden className="size-4" /></button>
            </span>
          </li>
        ))}
      </ol>
      <ul className="flex list-disc flex-col gap-1 pl-5 text-sm text-muted-foreground">
        <li>Questions come one at a time and get harder or easier with your answers. Answer each one to move on.</li>
        <li>After the last question you can review the section and change up to 3 answers, if time is left.</li>
        <li>One optional 10-minute break, after the first or second section.</li>
      </ul>
      <ErrorNote message={error} />
      <Button onClick={start} disabled={busy}>Start the GMAT mock</Button>
      <p className="text-sm text-muted-foreground">Examutor simulation; not an official GMAT score.</p>
    </Card>
  );
}
