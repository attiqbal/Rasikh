"use client";

import type { Question } from "@/lib/api";

// Renders a question and its answer entry. Shared by practice and the exam (the exam passes
// `quiet` for focus mode: no colour feedback, neutral choices).
export function QuestionBody({ q }: { q: Question }) {
  return (
    <div className="flex flex-col gap-4">
      {q.stimulus && (
        <div className="whitespace-pre-wrap rounded-md border border-border bg-muted p-4 text-[17px] leading-relaxed">
          {q.stimulus}
        </div>
      )}
      {q.figure?.svg && (
        // The SVG is drawn from the item's own numbers. It is shown through <img> so nothing inside it can run.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={`data:image/svg+xml;utf8,${encodeURIComponent(q.figure.svg)}`}
          alt={q.figure.alt_text}
          className="mx-auto h-auto w-full max-w-md rounded-md border border-border bg-white"
        />
      )}
      <p className="whitespace-pre-wrap text-lg leading-relaxed">{q.stem}</p>
    </div>
  );
}

export function Choices({
  options,
  value,
  eliminated = [],
  disabled,
  correct,
  onPick,
  onEliminate,
}: {
  options: string[];
  value: string | null;
  eliminated?: string[];
  disabled?: boolean;
  correct?: string;
  onPick: (letter: string) => void;
  onEliminate?: (letter: string) => void;
}) {
  return (
    <div className="flex flex-col gap-2" role="radiogroup" aria-label="Answer choices">
      {options.map((text, i) => {
        const letter = "ABCD"[i];
        const picked = value === letter;
        const crossed = eliminated.includes(letter);
        const isRight = correct === letter;
        const marker = correct ? (isRight ? "Correct answer" : picked ? "Your answer" : "") : "";
        return (
          <div key={letter} className="flex items-stretch gap-2">
            <button
              role="radio"
              aria-checked={picked}
              disabled={disabled}
              onClick={() => onPick(letter)}
              className={`flex min-h-14 flex-1 items-center gap-3 rounded-md border-2 px-4 py-3 text-left text-base ${
                picked ? "border-primary bg-muted" : "border-border bg-card"
              } ${crossed ? "line-through opacity-60" : ""} ${isRight ? "border-success" : ""}`}
            >
              <span className="grid size-8 shrink-0 place-items-center rounded-full border border-border font-semibold">
                {letter}
              </span>
              <span className="flex-1">{text.replace(/^[A-D]\)\s*/, "")}</span>
              {marker && <span className="text-sm font-semibold">{marker}</span>}
            </button>
            {onEliminate && (
              <button
                aria-label={`${crossed ? "Restore" : "Cross out"} choice ${letter}`}
                aria-pressed={crossed}
                onClick={() => onEliminate(letter)}
                className="min-h-14 w-12 rounded-md border border-border bg-card text-sm font-semibold"
              >
                {crossed ? "↺" : "✕"}
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}

const SPR_RE = /^-?[0-9]*[./]?[0-9]*$/;

/** Typed-answer box following the SPR entry rules: 5 characters, 6 with a minus sign. */
export function SprInput({
  value,
  disabled,
  onChange,
}: {
  value: string;
  disabled?: boolean;
  onChange: (v: string) => void;
}) {
  const max = value.startsWith("-") ? 6 : 5;
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium">Your answer</span>
      <input
        inputMode="decimal"
        autoComplete="off"
        disabled={disabled}
        value={value}
        maxLength={6}
        onChange={(e) => {
          const v = e.target.value.trim();
          if (SPR_RE.test(v) && v.length <= (v.startsWith("-") ? 6 : 5)) onChange(v);
        }}
        className="min-h-14 w-48 rounded-md border-2 border-border bg-card px-4 text-xl tabular-nums"
      />
      <span className="mt-1 block text-sm text-muted-foreground">
        Digits, one . or /, up to {max} characters. Fractions like 3/4 are fine.
      </span>
    </label>
  );
}
