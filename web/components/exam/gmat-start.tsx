"use client";

import { useState } from "react";
import { ArrowDown, ArrowUp } from "lucide-react";
import { ApiError, newKey, post, type ExamState } from "@/lib/api";
import { sectionName } from "@/lib/sections";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { SITE_NAME } from "@/lib/site";

const DEFAULT_ORDER = ["quantitative_reasoning", "verbal_reasoning", "data_insights"];
const LENGTH: Record<string, number> = { quantitative_reasoning: 21, verbal_reasoning: 23, data_insights: 20 }; // questions; 45 min each

/** Start a GMAT mock: the test taker chooses the section order, as on the real exam. */
export function GmatStart({ studentId }: { studentId: string }) {
  const t = useT();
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
      setError(err instanceof ApiError ? err.message : t("gmat.wrong"));
      setBusy(false);
    }
  }
  return (
    <Card className="flex flex-col gap-4">
      <h2 className="font-display text-2xl leading-[0.95]">{t("gmat.mockTitle")}</h2>
      <p className="text-sm">{t("gmat.order")}</p>
      <ol className="flex flex-col gap-2 text-sm">
        {order.map((s, i) => (
          <li key={s} className="flex items-center justify-between gap-3 rounded-md bg-muted px-4 py-2">
            <span>
              <span className="font-semibold text-heading">{i + 1}. {sectionName(s, t)}</span>
              <span className="block text-muted-foreground">{t("gmat.length", { n: LENGTH[s] })}</span>
            </span>
            <span className="flex gap-1">
              <button className="grid min-h-11 min-w-11 place-items-center rounded-md border border-border disabled:opacity-40" disabled={i === 0} onClick={() => move(i, -1)} aria-label={t("gmat.moveUp", { section: sectionName(s, t) })}><ArrowUp aria-hidden className="size-4" /></button>
              <button className="grid min-h-11 min-w-11 place-items-center rounded-md border border-border disabled:opacity-40" disabled={i === order.length - 1} onClick={() => move(i, 1)} aria-label={t("gmat.moveDown", { section: sectionName(s, t) })}><ArrowDown aria-hidden className="size-4" /></button>
            </span>
          </li>
        ))}
      </ol>
      <ul className="flex list-disc flex-col gap-1 ps-5 text-sm text-muted-foreground">
        <li>{t("gmat.rule1")}</li>
        <li>{t("gmat.rule2")}</li>
        <li>{t("gmat.rule3")}</li>
      </ul>
      <ErrorNote message={error} />
      <Button onClick={start} disabled={busy}>{t("gmat.start")}</Button>
      <p className="text-sm text-muted-foreground">{t("mock.notOfficial", { name: SITE_NAME, exam: "GMAT" })}</p>
    </Card>
  );
}
