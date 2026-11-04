"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, type Report } from "@/lib/api";
import { Card, ErrorNote } from "@/components/ui";
import { RichText } from "@/components/rich-text";

const NAMES: Record<string, string> = { reading_writing: "Reading and Writing", math: "Math" };

export default function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [rep, setRep] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [only, setOnly] = useState<"all" | "wrong">("wrong");
  useEffect(() => {
    get<Report>(`/exams/${id}/report`)
      .then(setRep)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the report."));
  }, [id]);
  if (error) return <ErrorNote message={error} />;
  if (!rep) return <p>Loading…</p>;
  const rows = rep.review.filter((r) => r.counted && (only === "all" || !r.correct));
  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Your mock results</h1>
      <p className="text-sm text-muted-foreground">{rep.label}</p>
      {rep.estimate ? (
        <Card>
          <p className="font-display text-2xl font-light">Examutor estimate: {rep.estimate.low} to {rep.estimate.high}</p>
        </Card>
      ) : (
        <Card>
          <p>
            Score estimates switch on once our questions have been fully reviewed. For now you
            get exact counts, which are always right.
          </p>
        </Card>
      )}
      {Object.entries(rep.counts.sections).map(([sec, v]) => (
        <Card key={sec}>
          <h2 className="font-display text-2xl leading-[0.95]">{NAMES[sec] ?? sec}: {v.correct} of {v.scored}</h2>
          <ul className="mt-2 flex flex-col gap-1 text-sm">
            {Object.entries(v.modules).map(([n, m]) => (
              <li key={n} className="flex justify-between">
                <span>Module {n}{m.route ? ` (${m.route} route)` : ""}</span>
                <span className="tabular-nums">{m.correct}/{m.scored}</span>
              </li>
            ))}
          </ul>
        </Card>
      ))}
      <Card>
        <h2 className="mb-2 font-display text-2xl leading-[0.95]">By skill</h2>
        <ul className="flex flex-col gap-1 text-sm">
          {Object.entries(rep.counts.skills).sort().map(([k, v]) => (
            <li key={k} className="flex justify-between"><span>{k}</span><span className="tabular-nums">{v.correct}/{v.scored}</span></li>
          ))}
        </ul>
      </Card>
      <div className="flex items-center justify-between">
        <h2 className="font-display text-2xl leading-[0.95]">Review questions</h2>
        <button className="min-h-11 font-semibold text-primary underline" onClick={() => setOnly(only === "all" ? "wrong" : "all")}>
          {only === "all" ? "Show only misses" : "Show all"}
        </button>
      </div>
      {rows.length === 0 && <p>Nothing to show here.</p>}
      {rows.map((r) => (
        <Card key={`${r.section}-${r.module_no}-${r.position}`} className="flex flex-col gap-2">
          <p className="text-sm text-muted-foreground">{NAMES[r.section]}, Module {r.module_no}, question {r.position}</p>
          {r.question.stimulus && (
            <RichText text={r.question.stimulus} math={r.question.section === "math"} className="rounded-sm bg-muted p-3 text-sm" />
          )}
          <RichText text={r.question.stem} math={r.question.section === "math"} />
          {r.question.options && (
            <ul className="text-sm">
              {r.question.options.map((o) => <li key={o}><RichText text={o} math={r.question.section === "math"} inline /></li>)}
            </ul>
          )}
          <p className="font-semibold">
            {r.correct ? "Correct" : "Incorrect"}. Your answer: {r.your_answer ?? "no answer"}. Correct answer: {r.feedback.correct_answer}.
          </p>
          {r.feedback.explanation && (
            <RichText text={r.feedback.explanation} math={r.question.section === "math"} className="text-sm" />
          )}
        </Card>
      ))}
      <a href="/app" className="font-semibold text-primary underline">Back home</a>
    </div>
  );
}
