"use client";

import { useMemo, useState } from "react";
import type { Question } from "@/lib/api";
import { MathReference } from "./math-reference";
import { RichText } from "./rich-text";
import { correctParts } from "@/lib/answer-text";
import { itemLang, type ItemLang } from "@/lib/item-lang";
import { useT } from "@/components/i18n-provider";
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
    <div className="flex flex-col gap-4" {...itemLang(q)}>
      {q.stimulus && (
        <RichText
          text={q.stimulus} math={math}
          className="rounded-md border border-border bg-muted p-4 text-[17px] leading-relaxed"
        />
      )}
      {figure}
      {q.table && <DataTable rows={q.table} />}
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
  const t = useT();
  const tool = "min-h-11 rounded-full border border-border px-3 text-sm font-semibold disabled:opacity-50";
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-2" role="toolbar" aria-label={t("question.readingTools")}>
        <button
          className={tool}
          disabled={!hasSelection}
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => highlightSelection(ids, update)}
        >
          {t("question.highlight")}
        </button>
        {any && <button className={tool} onClick={clear}>{t("question.clearHighlights")}</button>}
        <button className={tool} aria-pressed={reader} onClick={() => setReader(!reader)}>{t("question.lineReader")}</button>
        {q.section === "math" && (
          <button className={tool} aria-pressed={formulas} onClick={() => setFormulas(!formulas)}>{t("question.formulas")}</button>
        )}
      </div>
      {formulas && <MathReference />}
      <LineReader on={reader}>
        <div className="flex flex-col gap-4" {...itemLang(q)}>
          {q.stimulus && (
            <RichText
              id={ids.stimulus} field="stimulus" text={q.stimulus} math={math}
              ranges={marks.stimulus ?? []} onRemove={(at) => remove("stimulus", at)}
              className="rounded-md border border-border bg-muted p-4 text-[17px] leading-relaxed"
            />
          )}
          {figure}
          {q.table && <DataTable rows={q.table} />}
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

const LETTERS = "ABCDEF";
// What an Arabic item shows for choices A to F (أ ب ج د هـ و). Only the label changes: the answer
// sent and marked is still the Latin letter.
const AR_LETTERS = ["أ", "ب", "ج", "د", "هـ", "و"];
const shownLetter = (i: number, lang?: ItemLang) => (lang === "ar" ? AR_LETTERS[i] : LETTERS[i]);
/** A choice code ("A") as the item shows it: an Arabic letter when the item is in Arabic. */
export const choiceLetter = (code: string, lang?: ItemLang) => {
  const i = LETTERS.indexOf(code);
  return i >= 0 ? shownLetter(i, lang) : code;
};

export function Choices({
  options,
  value,
  eliminated = [],
  disabled,
  correct,
  onPick,
  onEliminate,
  math,
  lang,
}: {
  options: string[];
  math?: boolean;
  /** The item's language: an Arabic item labels its choices أ ب ج د. */
  lang?: ItemLang;
  value: string | null;
  eliminated?: string[];
  disabled?: boolean;
  correct?: string;
  onPick: (letter: string) => void;
  onEliminate?: (letter: string) => void;
}) {
  const t = useT();
  return (
    <div className="flex flex-col gap-2" role="radiogroup" aria-label={t("question.answerChoices")}>
      {options.map((text, i) => {
        const letter = LETTERS[i];
        const picked = value === letter;
        const crossed = eliminated.includes(letter);
        const isRight = correct === letter;
        const marker = correct ? (isRight ? t("question.correctAnswer") : picked ? t("question.yourAnswer") : "") : "";
        return (
          <div key={letter} className="flex items-stretch gap-2">
            <button
              role="radio"
              aria-checked={picked}
              disabled={disabled}
              onClick={() => onPick(letter)}
              className={`flex min-h-14 flex-1 items-center gap-3 rounded-md border-2 px-4 py-3 text-start text-base ${
                picked ? "border-primary bg-muted" : "border-border bg-card"
              } ${crossed ? "line-through opacity-60" : ""} ${isRight ? "border-success" : ""}`}
            >
              <span className="grid size-8 shrink-0 place-items-center rounded-full border border-border font-semibold">
                {shownLetter(i, lang)}
              </span>
              <RichText text={text.replace(/^[A-F]\)\s*/, "")} math={math} inline className="flex-1" />
              {marker && <span className="text-sm font-semibold">{marker}</span>}
            </button>
            {onEliminate && (
              <button
                aria-label={t(crossed ? "question.restoreChoice" : "question.crossOutChoice", { letter: shownLetter(i, lang) })}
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
  const t = useT();
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium">{t("question.yourAnswer")}</span>
      <input
        dir="ltr"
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
        {t("question.sprHint", { max })}
      </span>
    </label>
  );
}

/** A data table given with the question (GMAT Table Analysis); the first row is the header. */
function DataTable({ rows }: { rows: string[][] }) {
  const [head, ...body] = rows;
  return (
    <div className="overflow-x-auto rounded-md border border-border">
      <table className="w-full text-start text-sm tabular-nums">
        <thead className="bg-muted">
          <tr>{head.map((h) => <th key={h} scope="col" className="px-3 py-2 font-semibold">{h}</th>)}</tr>
        </thead>
        <tbody>
          {body.map((r, i) => (
            <tr key={i} className="border-t border-border">
              {r.map((c, j) => (j === 0 ? <th key={j} scope="row" className="px-3 py-2 font-medium">{c}</th> : <td key={j} className="px-3 py-2">{c}</td>))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const CHOICE_TYPES = ["multiple_choice", "quantitative_comparison", "data_sufficiency"];

/**
 * Answer entry for every answer type the server marks (scoring/marking.py): one choice, several
 * choices ("A,D"), one pick per part ("B|A"), Yes/No per statement ("Y|N|N") or a typed number.
 * A multi-part answer is reported only once every part has a pick; until then it is null.
 */
export function AnswerEntry({ q, value, onChange, eliminated, onEliminate, disabled, correct }: {
  q: Question;
  value: string | null;
  onChange: (v: string | null) => void;
  eliminated?: string[];
  onEliminate?: (letter: string) => void;
  /** Locked after the answer is checked (practice). */
  disabled?: boolean;
  /** Marks the right choice(s) once checked. */
  correct?: string;
}) {
  // The answer area takes the item's own language and direction (WS1).
  return (
    <div className="contents" {...itemLang(q)}>
      <Entry q={q} value={value} onChange={onChange} eliminated={eliminated} onEliminate={onEliminate}
        disabled={disabled} correct={correct} />
    </div>
  );
}

function Entry({ q, value, onChange, eliminated, onEliminate, disabled, correct }: Parameters<typeof AnswerEntry>[0]) {
  const math = q.section === "math" || q.section === "quantitative_reasoning";
  if (CHOICE_TYPES.includes(q.answer_type)) {
    return (
      <Choices options={q.options ?? []} math={math} lang={itemLang(q).lang} value={value} eliminated={eliminated}
        disabled={disabled} correct={correct} onPick={onChange} onEliminate={onEliminate} />
    );
  }
  // A disabled fieldset locks every button and box inside it.
  const wrap = (node: React.ReactNode) => {
    if (!disabled) return node;
    return <fieldset disabled className="contents">{node}</fieldset>;
  };
  if (q.answer_type === "multi_select") return wrap(<MultiSelect q={q} value={value} onChange={onChange} correct={correct} />);
  if (q.answer_type === "table_analysis" || q.blanks || q.columns) {
    return wrap(<Parts q={q} value={value} onChange={onChange} correct={correct} />);
  }
  return <SprInput value={value ?? ""} disabled={disabled} onChange={(v) => onChange(v || null)} />;
}

function MultiSelect({ q, value, onChange, correct }: { q: Question; value: string | null; onChange: (v: string | null) => void; correct?: string }) {
  const t = useT();
  const lang = itemLang(q).lang;
  const right = new Set(correct ? correctParts(q, correct) : []);
  const picked = new Set((value ?? "").split(",").filter(Boolean));
  const toggle = (l: string) => {
    const next = new Set(picked);
    if (next.has(l)) next.delete(l);
    else next.add(l);
    onChange(next.size ? [...next].sort().join(",") : null);
  };
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium">
        {Number.isInteger(q.select_count) ? t("question.selectN", { n: q.select_count ?? 0 }) : t("question.selectAll")}
      </legend>
      {(q.options ?? []).map((text, i) => {
        const l = LETTERS[i];
        return (
          <label key={l} className={`flex min-h-14 items-center gap-3 rounded-md border-2 px-4 py-3 ${right.has(l) ? "border-success bg-muted" : picked.has(l) ? "border-primary bg-muted" : "border-border bg-card"}`}>
            <input type="checkbox" checked={picked.has(l)} onChange={() => toggle(l)} className="size-5" />
            <span className="font-semibold">{shownLetter(i, lang)}</span>
            <RichText text={text.replace(/^[A-F]\)\s*/, "")} inline className="flex-1" />
            {right.has(l) && <span className="text-sm font-semibold">{t("question.correctAnswer")}</span>}
          </label>
        );
      })}
    </fieldset>
  );
}

/** One pick per part: blanks, two-part columns, or Yes/No statements. */
function Parts({ q, value, onChange, correct }: { q: Question; value: string | null; onChange: (v: string | null) => void; correct?: string }) {
  const t = useT();
  const rightCodes = correct ? correct.split("|") : [];
  const yesNo = q.answer_type === "table_analysis";
  const parts: { label: string; options: string[] }[] = yesNo
    ? (q.statements ?? []).map((st) => ({ label: st, options: q.statement_options ?? [t("question.yes"), t("question.no")] }))
    : q.blanks
      ? q.blanks.map((b, i) => ({ label: t("question.blank", { label: b.label ?? i + 1 }), options: b.options }))
      : (q.columns ?? []).map((c) => ({ label: c, options: q.options ?? [] }));
  const [draft, setDraft] = useState<string[]>(() => {
    const cur = (value ?? "").split("|");
    return parts.map((_, i) => cur[i] ?? "");
  });
  const codeOf = (i: number) => (yesNo ? (i === 0 ? "Y" : "N") : LETTERS[i]);
  const pick = (part: number, code: string) => {
    const next = draft.map((d, i) => (i === part ? code : d));
    setDraft(next);
    onChange(next.every(Boolean) ? next.join("|") : null);
  };
  return (
    <div className="flex flex-col gap-4">
      {parts.map((p, pi) => (
        <fieldset key={pi} className="flex flex-col gap-2 rounded-md border border-border p-3">
          <legend className="px-1 font-medium">{p.label}</legend>
          <div className={`flex gap-2 ${yesNo ? "flex-row" : "flex-col"}`} role="radiogroup" aria-label={p.label}>
            {p.options.map((opt, oi) => {
              const code = codeOf(oi);
              const on = draft[pi] === code;
              const isRight = rightCodes[pi] === code;
              return (
                <button key={oi} role="radio" aria-checked={on} onClick={() => pick(pi, code)}
                  className={`flex min-h-11 items-center gap-2 rounded-md border-2 px-3 py-2 text-start ${isRight ? "border-success bg-muted" : on ? "border-primary bg-muted" : "border-border bg-card"}`}>
                  <RichText text={opt.replace(/^[A-F]\)\s*/, "")} inline />
                  {isRight && <span className="ms-auto text-sm font-semibold">{t("question.correctAnswer")}</span>}
                </button>
              );
            })}
          </div>
        </fieldset>
      ))}
      {!draft.every(Boolean) && <p className="text-sm text-muted-foreground">{t("question.onePerPart")}</p>}
    </div>
  );
}
