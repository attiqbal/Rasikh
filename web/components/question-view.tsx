"use client";

import { useMemo, useState } from "react";
import type { Question } from "@/lib/api";
import { MathReference } from "./math-reference";
import { RichText } from "./rich-text";
import { LineReader, highlightSelection, useHasSelection, useHighlights } from "./reading-tools";

// Renders a question and its answer entry. Shared by practice and the exam (the exam passes
// `quiet` for focus mode: no colour feedback, neutral choices).
export function QuestionBody({ q, tools }: { q: Question; tools?: { key: string } }) {
  const figure = q.figure?.svg && (
    // The SVG is drawn from the item's own numbers. It is shown through <img> so nothing inside it can run.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={`data:image/svg+xml;utf8,${encodeURIComponent(q.figure.svg)}`}
      alt={q.figure.alt_text}
      className="mx-auto h-auto w-full max-w-md rounded-md border border-border bg-white"
    />
  );
  const math = q.section === "math";
  if (tools) return <ToolsBody q={q} storeKey={tools.key} figure={figure || null} />;
  return (
    <div className="flex flex-col gap-4">
      {q.stimulus && (
        <RichText
          text={q.stimulus} math={math}
          className="rounded-md border border-border bg-muted p-4 text-[17px] leading-relaxed"
        />
      )}
      {figure}
      <RichText text={q.stem} math={math} className="text-lg leading-relaxed" />
    </div>
  );
}

// The question with study tools: highlights, a line reader, and (for math) a formula list.
function ToolsBody({ q, storeKey, figure }: { q: Question; storeKey: string; figure: React.ReactNode }) {
  const { marks, update, clear, any } = useHighlights(`examutor.hl:${storeKey}:${q.question_id}`);
  const [reader, setReader] = useState(false);
  const [formulas, setFormulas] = useState(false);
  const ids = useMemo(() => ({ stimulus: "tool-stimulus", stem: "tool-stem" }), []);
  const idList = useMemo(() => Object.values(ids), [ids]);
  const hasSelection = useHasSelection(idList);
  const remove = (field: string, at: number) =>
    update(field, (cur) => cur.filter((r) => !(at >= r.start && at < r.end)));
  const math = q.section === "math";
  const tool = "min-h-11 rounded-full border border-border px-3 text-sm font-semibold disabled:opacity-50";
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-2" role="toolbar" aria-label="Reading tools">
        <button
          className={tool}
          disabled={!hasSelection}
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => highlightSelection(ids, update)}
        >
          Highlight selection
        </button>
        {any && <button className={tool} onClick={clear}>Clear highlights</button>}
        <button className={tool} aria-pressed={reader} onClick={() => setReader(!reader)}>Line reader</button>
        {q.section === "math" && (
          <button className={tool} aria-pressed={formulas} onClick={() => setFormulas(!formulas)}>Formulas</button>
        )}
      </div>
      {formulas && <MathReference />}
      <LineReader on={reader}>
        <div className="flex flex-col gap-4">
          {q.stimulus && (
            <RichText
              id={ids.stimulus} field="stimulus" text={q.stimulus} math={math}
              ranges={marks.stimulus ?? []} onRemove={(at) => remove("stimulus", at)}
              className="rounded-md border border-border bg-muted p-4 text-[17px] leading-relaxed"
            />
          )}
          {figure}
          <RichText
            id={ids.stem} field="stem" text={q.stem} math={math}
            ranges={marks.stem ?? []} onRemove={(at) => remove("stem", at)}
            className="text-lg leading-relaxed"
          />
        </div>
      </LineReader>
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
  math,
}: {
  options: string[];
  math?: boolean;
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
              <RichText text={text.replace(/^[A-D]\)\s*/, "")} math={math} inline className="flex-1" />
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
