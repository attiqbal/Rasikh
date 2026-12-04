"use client";

import { SECTION_NAMES } from "@/lib/sections";
import { use, useEffect, useState } from "react";
import { ApiError, get, type Report } from "@/lib/api";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { Crumbs } from "@/components/app-nav";
import { RichText } from "@/components/rich-text";
import { Bar } from "@/components/progress";
import { skillName } from "@/lib/catalogue";
import { useCurrentStudent } from "@/lib/current-student";
import { PACE_LABEL, paceAdvice, span } from "@/lib/mock-pace";
import { MIN_SKILL_QUESTIONS, rankSkills } from "@/lib/report-skills";
import { ReviewAnswers } from "@/components/exam/review-answers";

const NAMES = SECTION_NAMES;

export default function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [rep, setRep] = useState<Report | null>(null);
  useTabTitle("Mock results");
  const [error, setError] = useState<string | null>(null);
  const [only, setOnly] = useState<"all" | "wrong">("wrong");
  const student = useCurrentStudent();
  useEffect(() => {
    get<Report>(`/exams/${id}/report`)
      .then(setRep)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the report."));
  }, [id]);
  if (error) return <ErrorNote message={error} />;
  if (!rep) return <p>Loading…</p>;
  const rows = rep.review.filter((r) => r.counted && (only === "all" || !r.correct));
  const area = student ? `/app/s/${student.id}` : null;
  // Skills with enough questions to tell, most marks lost first; the rest are listed unranked.
  const { ranked, tooFew, toWork } = rankSkills(rep.counts.skills);
  const unit = rep.unit ?? "Module";
  const incomplete = rep.counts.incomplete ?? [];
  return (
    <div className="flex flex-col gap-5">
      <Crumbs trail={[{ label: "Mock", href: area ? `${area}/mock` : "/app/exam" }, { label: "Results" }]} />
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Your mock results</h1>
      <p className="text-sm text-muted-foreground">{rep.label}</p>
      {rep.estimate ? (
        <Card>
          <p className="font-display text-2xl font-light">Examutor estimate: {rep.estimate.low} to {rep.estimate.high}</p>
        </Card>
      ) : (
        <Card>
          <p>
            Examutor does not give a score estimate yet. You get exact counts of the questions you got right,
            which are always correct. A question you left blank counts as wrong here.
          </p>
        </Card>
      )}
      {incomplete.length > 0 && (
        <Card className="border-2 border-warning">
          <p className="font-semibold">This mock is marked incomplete.</p>
          <p className="mt-1 text-sm">
            You did not answer any question in {incomplete.map((s) => NAMES[s] ?? s).join(" or ")}. The counts below are
            correct, but this mock is left out of your trend and your skill map, so it does not look like a real result.
          </p>
        </Card>
      )}
      {(rep.repeated_questions ?? 0) > 0 && (
        <p className="text-sm text-muted-foreground">
          {rep.repeated_questions} of these questions you had met before. We only repeat questions when our bank is
          too small for a new set, so this mock may read a little easier than a fresh one.
        </p>
      )}
      {Object.entries(rep.counts.sections).map(([sec, v]) => (
        <Card key={sec}>
          <h2 className="font-display text-2xl leading-[0.95]">{NAMES[sec] ?? sec}: {v.correct} of {v.scored}</h2>
          <ul className="mt-2 flex flex-col gap-1 text-sm">
            {Object.entries(v.modules).map(([n, m]) => (
              <li key={n} className="flex justify-between">
                <span>
                  {m.unreached !== undefined
                    ? `Questions not reached: ${m.unreached} (counted as wrong)`
                    : `${unit} ${n}${m.route ? ` (${m.route} route)` : ""}${m.band != null ? ` (reached band ${m.band} of 7)` : ""}`}
                </span>
                <span className="tabular-nums">{m.correct}/{m.scored}</span>
              </li>
            ))}
          </ul>
        </Card>
      ))}
      {rep.pacing.timed > 0 && (
        <Card className="flex flex-col gap-4">
          <div>
            <h2 className="font-display text-2xl leading-[0.95]">Where your time went</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Your usual time on a question against the time the test allows for one. A study aid: time never changes a mark.
            </p>
          </div>
          <ul className="flex flex-col gap-4">
            {Object.entries(rep.pacing.sections).filter(([, p]) => p.timed > 0 && p.median_seconds !== null).map(([sec, p]) => {
              const advice = paceAdvice(p);
              return (
                <li key={sec} className="flex flex-col gap-2 rounded-md bg-muted px-4 py-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                    <span className="font-semibold text-heading">{NAMES[sec] ?? sec}</span>
                    <span className="text-sm tabular-nums">
                      You: {span(p.median_seconds!)} a question{p.target_seconds ? ` · Test allows: ${span(p.target_seconds)}` : ""}
                    </span>
                  </div>
                  <dl className="grid grid-cols-3 gap-2 text-center text-sm">
                    <Stat n={p.rushed_misses} label="Rushed misses" />
                    <Stat n={p.slow_misses} label="Slow misses" />
                    <Stat n={p.slow_correct} label="Slow but right" />
                  </dl>
                  {advice && <p className="text-sm">{advice}</p>}
                </li>
              );
            })}
          </ul>
        </Card>
      )}
      {area && toWork.length > 0 && (
        <Card className="flex flex-col gap-3 border-2 border-primary">
          <h2 className="font-display text-2xl leading-[0.95]">What to work on next</h2>
          <p className="text-sm text-muted-foreground">The skills where this mock lost the most marks. Read the lesson, then practise.</p>
          <ul className="flex flex-col gap-2">
            {toWork.map(([k, v]) => (
              <li key={k}>
                <a href={`${area}/lessons/LESSON-${k}`} className="flex min-h-12 items-center justify-between gap-3 rounded-md border border-border px-4 py-2 hover:border-primary">
                  <span className="font-medium text-heading">{skillName(k)}</span>
                  <span className="shrink-0 text-sm text-muted-foreground">{v.correct}/{v.scored} · Lesson →</span>
                </a>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card>
        <h2 className="mb-3 font-display text-2xl leading-[0.95]">By skill</h2>
        <ul className="flex flex-col gap-3 text-sm">
          {ranked.map(([k, v]) => (
            <li key={k} className="flex flex-col gap-1">
              <div className="flex justify-between gap-3"><span>{skillName(k)}</span><span className="tabular-nums">{v.correct}/{v.scored}</span></div>
              <Bar value={v.correct} max={Math.max(v.scored, 1)} label={`${skillName(k)} correct`} />
            </li>
          ))}
          {tooFew.map(([k, v]) => (
            <li key={k} className="flex justify-between gap-3 text-muted-foreground">
              <span>{skillName(k)}</span>
              <span className="tabular-nums">{v.correct}/{v.scored} · too few questions to tell</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-muted-foreground">
          A skill is ranked once the mock asked at least {MIN_SKILL_QUESTIONS} questions on it. Your skill map learns from the questions you answered.
        </p>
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
          <p className="text-sm text-muted-foreground">{NAMES[r.section] ?? r.section}{r.number || r.section.startsWith("session_") ? "" : `, ${unit} ${r.module_no}`}, question {r.number ?? r.position}</p>
          {r.question.stimulus && (
            <RichText text={r.question.stimulus} math={r.question.section === "math"} className="rounded-sm bg-muted p-3 text-sm" />
          )}
          <RichText text={r.question.stem} math={r.question.section === "math"} />
          <ReviewAnswers question={r.question} yours={r.your_answer} correct={r.feedback.correct_answer} />
          <p className="font-semibold">
            {r.correct ? "Correct" : "Incorrect"}.
          </p>
          {r.seconds !== null && (
            <p className="text-sm text-muted-foreground">
              Time: {span(r.seconds)}{r.pace ? ` · ${PACE_LABEL[r.pace]}` : ""}
            </p>
          )}
          {r.feedback.explanation && (
            <RichText text={r.feedback.explanation} math={r.question.section === "math"} className="text-sm" />
          )}
        </Card>
      ))}
      <div className="flex flex-wrap gap-x-5 gap-y-1">
        <a href={area ? `${area}/skills` : "/app/practice"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Skill map</a>
        <a href={area ? `${area}/mock` : "/app/exam"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Mock exams</a>
        <a href={area ?? "/app"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Home</a>
      </div>
    </div>
  );
}

function Stat({ n, label }: { n: number; label: string }) {
  return (
    <div className="flex flex-col-reverse rounded-md bg-card px-2 py-2">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="font-display text-2xl tabular-nums text-heading">{n}</dd>
    </div>
  );
}
