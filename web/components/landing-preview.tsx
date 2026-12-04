"use client";

import { useState } from "react";
import { BookOpen, Check, ChartLine, Clock, Flame, PlayCircle, Sigma, Timer, X } from "lucide-react";

// "Look inside" on the signed-out landing page: static sample screens a visitor can try without an
// account. Nothing here talks to the API; the sample question and its key live in this file and are
// shown only as a demo (real answer keys are decided server-side, CLAUDE.md invariant 1).

type TabId = "practice" | "lesson" | "mock" | "progress";

const TABS: { id: TabId; label: string; icon: typeof Sigma }[] = [
  { id: "practice", label: "Practice", icon: Sigma },
  { id: "lesson", label: "Lessons", icon: BookOpen },
  { id: "mock", label: "Mock tests", icon: Timer },
  { id: "progress", label: "Progress", icon: ChartLine },
];

export function LandingPreview() {
  const [tab, setTab] = useState<TabId>("practice");
  return (
    <div className="mx-auto w-full max-w-3xl">
      <div role="tablist" aria-label="Sample screens" className="flex flex-wrap justify-center gap-2">
        {TABS.map(({ id, label, icon: Icon }) => {
          const active = id === tab;
          return (
            <button
              key={id}
              role="tab"
              type="button"
              id={`preview-tab-${id}`}
              aria-selected={active}
              aria-controls={`preview-panel-${id}`}
              onClick={() => setTab(id)}
              className={`inline-flex min-h-11 items-center gap-2 rounded-full border-2 px-4 text-sm font-medium transition ${
                active ? "border-primary bg-primary text-primary-foreground" : "border-hairline text-heading hover:border-primary"
              }`}
            >
              <Icon aria-hidden className="size-4" strokeWidth={2.25} />
              {label}
            </button>
          );
        })}
      </div>
      <div
        role="tabpanel"
        id={`preview-panel-${tab}`}
        aria-labelledby={`preview-tab-${tab}`}
        className="mt-6 rounded-[var(--radius-xl)] bg-card p-5 text-left sm:p-8"
      >
        {tab === "practice" && <PracticeSample />}
        {tab === "lesson" && <LessonSample />}
        {tab === "mock" && <MockSample />}
        {tab === "progress" && <ProgressSample />}
      </div>
      <p className="mt-4 text-center text-sm text-muted-foreground">Sample screens. Sign up free to use the real thing.</p>
    </div>
  );
}

const SAMPLE = {
  skill: "Linear functions",
  stem: "A gym charges a one-time joining fee of $25 and then $15 for each month. Which expression gives the total cost, in dollars, for m months?",
  choices: ["15 + 25m", "25 + 15m", "40m", "25m − 15"],
  answer: 1,
  why: "The $25 fee is paid once, so it is the constant. The $15 is paid every month, so it multiplies m. Total cost = 25 + 15m.",
};

function PracticeSample() {
  const [picked, setPicked] = useState<number | null>(null);
  const [checked, setChecked] = useState(false);
  const right = checked && picked === SAMPLE.answer;
  return (
    <div>
      <div className="flex items-center justify-between gap-3 text-sm">
        <span className="eyebrow text-muted-foreground">{SAMPLE.skill}</span>
        <span className="eyebrow rounded-full border border-hairline px-3 py-1 text-muted-foreground">Try it</span>
      </div>
      <p className="mt-5 text-lg leading-relaxed text-heading">{SAMPLE.stem}</p>
      <fieldset className="mt-5 grid gap-2" disabled={checked}>
        <legend className="sr-only">Choose an answer</legend>
        {SAMPLE.choices.map((c, i) => {
          const isPicked = picked === i;
          const showRight = checked && i === SAMPLE.answer;
          const showWrong = checked && isPicked && i !== SAMPLE.answer;
          return (
            <label
              key={c}
              className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-[var(--radius-md)] border px-3 transition ${
                showRight ? "border-success" : showWrong ? "border-danger" : isPicked ? "border-primary" : "border-hairline hover:border-border"
              }`}
            >
              <input type="radio" name="sample" className="sr-only" checked={isPicked} onChange={() => setPicked(i)} />
              <span
                className={`grid size-7 shrink-0 place-items-center rounded-full font-mono text-sm ${
                  showRight ? "bg-success text-background" : isPicked ? "bg-primary text-primary-foreground" : "border border-border"
                }`}
              >
                {String.fromCharCode(65 + i)}
              </span>
              <span className="font-mono text-heading">{c}</span>
              {showRight && <Check aria-hidden className="ml-auto size-5 text-success" />}
              {showWrong && <X aria-hidden className="ml-auto size-5 text-danger" />}
            </label>
          );
        })}
      </fieldset>
      {!checked ? (
        <button
          type="button"
          disabled={picked === null}
          onClick={() => setChecked(true)}
          className="mt-5 inline-flex min-h-12 items-center rounded-full bg-primary px-6 font-medium text-primary-foreground transition disabled:opacity-40"
        >
          Check answer
        </button>
      ) : (
        <div role="status" className="mt-5 rounded-[var(--radius-md)] bg-muted p-4">
          <p className={`font-medium ${right ? "text-success" : "text-danger"}`}>{right ? "Correct." : "Not quite. The answer is B."}</p>
          <p className="mt-1 text-foreground">{SAMPLE.why}</p>
          <button
            type="button"
            onClick={() => {
              setPicked(null);
              setChecked(false);
            }}
            className="mt-3 text-sm font-medium text-primary underline underline-offset-4"
          >
            Pick again
          </button>
        </div>
      )}
    </div>
  );
}

function LessonSample() {
  const [shown, setShown] = useState(1);
  const steps = [
    "Find what changes. Here the cost grows by the same amount each month: that is the rate (slope).",
    "Find what happens once. A fee paid one time does not grow: that is the starting value (intercept).",
    "Write it as start + rate × time. Check it with a small number, like m = 1.",
  ];
  return (
    <div>
      <span className="eyebrow text-muted-foreground">Lesson · Linear functions</span>
      <h3 className="mt-3 font-display text-3xl leading-[0.95] text-heading">Turning a word problem into an equation</h3>
      <div className="mt-5 flex items-center gap-3 rounded-[var(--radius-md)] border border-hairline p-3">
        <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground">
          <PlayCircle className="size-6" strokeWidth={2} />
        </span>
        <span className="grid">
          <span className="font-medium text-heading">Short animated video</span>
          <span className="text-sm text-muted-foreground">About 5 minutes, with a practice set straight after</span>
        </span>
      </div>
      <ol className="mt-5 grid gap-2">
        {steps.slice(0, shown).map((s, i) => (
          <li key={s} className="flex gap-3 rounded-[var(--radius-md)] bg-muted p-4 text-foreground">
            <span className="grid size-7 shrink-0 place-items-center rounded-full bg-primary font-display text-sm text-primary-foreground">
              {i + 1}
            </span>
            {s}
          </li>
        ))}
      </ol>
      {shown < steps.length ? (
        <button
          type="button"
          onClick={() => setShown(shown + 1)}
          className="mt-4 inline-flex min-h-11 items-center rounded-full border-2 border-primary px-5 text-sm font-medium text-heading"
        >
          Show next step
        </button>
      ) : (
        <p className="mt-4 text-sm text-muted-foreground">Stuck on a step? Ask the tutor right inside the lesson.</p>
      )}
    </div>
  );
}

function MockSample() {
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-hairline pb-4 text-sm">
        <span className="font-medium text-heading">Math · Module 1 · Question 7 of 22</span>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-muted px-3 py-1 font-mono tabular-nums text-heading">
          <Clock aria-hidden className="size-4" /> 24:13
        </span>
      </div>
      <p className="mt-5 leading-relaxed text-heading">
        The table shows the number of tickets a school sold on three days. What is the mean number of tickets sold per day?
      </p>
      <table className="mt-4 w-full max-w-sm border-collapse text-sm">
        <thead>
          <tr>
            <th scope="col" className="border border-hairline px-3 py-2 text-left font-medium text-heading">Day</th>
            <th scope="col" className="border border-hairline px-3 py-2 text-right font-medium text-heading">Tickets sold</th>
          </tr>
        </thead>
        <tbody className="tabular-nums text-foreground">
          {[["Monday", 42], ["Tuesday", 57], ["Wednesday", 63]].map(([d, n]) => (
            <tr key={d}>
              <td className="border border-hairline px-3 py-2">{d}</td>
              <td className="border border-hairline px-3 py-2 text-right">{n}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="mt-6 grid gap-2 text-sm text-foreground sm:grid-cols-3">
        <li className="rounded-[var(--radius-md)] bg-muted p-3">Real timing with a server clock</li>
        <li className="rounded-[var(--radius-md)] bg-muted p-3">Adaptive second module</li>
        <li className="rounded-[var(--radius-md)] bg-muted p-3">Built-in graphing calculator</li>
      </ul>
    </div>
  );
}

function ProgressSample() {
  const skills = [
    { name: "Words in context", value: 82 },
    { name: "Linear functions", value: 64 },
    { name: "Sentence boundaries", value: 41 },
    { name: "Data and statistics", value: 28 },
  ];
  return (
    <div>
      <div className="flex items-center justify-between gap-3">
        <span className="eyebrow text-muted-foreground">Your skill map</span>
        <span className="eyebrow inline-flex items-center gap-1.5 rounded-full bg-energy px-3 py-1 text-energy-foreground">
          <Flame aria-hidden className="size-4" strokeWidth={1.5} /> 6 days
        </span>
      </div>
      <ul className="mt-5 grid gap-4">
        {skills.map((s) => (
          <li key={s.name} className="grid gap-1">
            <span className="flex justify-between text-sm text-foreground">
              {s.name} <span className="tabular-nums text-muted-foreground">{s.value}%</span>
            </span>
            <span className="h-2 overflow-hidden rounded-full bg-muted">
              <span className="block h-full rounded-full bg-primary" style={{ width: `${s.value}%` }} />
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-5 rounded-[var(--radius-md)] bg-muted p-4 text-foreground">
        <span className="font-medium text-heading">Next up:</span> a 10-question set on data and statistics, then a
        2-minute flashcard review of yesterday&apos;s misses.
      </p>
    </div>
  );
}
