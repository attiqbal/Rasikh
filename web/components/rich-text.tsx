"use client";

import { Fragment, useMemo, type ReactNode } from "react";
import { mathTokens, parseBlocks, type MathToken, type Run } from "@/lib/rich-text";
import type { Range } from "./reading-tools";
import { useT } from "@/components/i18n-provider";

// Lays out question text: paragraphs, real tables, note lists, "Text 1"/"Text 2" labels and, for
// maths, exponents, roots and symbols. With `ranges` it also shows reading-tool highlights; every
// piece of text carries data-start (its offset in the raw text) so a new selection can be turned
// back into offsets. Notation such as x² is one unit (data-start and data-end), highlighted whole.

type Marks = { ranges: Range[]; onRemove: (at: number) => void };

const markClass = "cursor-pointer rounded-sm bg-accent px-0.5 text-accent-foreground";

function hit(ranges: Range[], start: number, end: number) {
  return ranges.some((r) => r.start < end && r.end > start);
}

/** Plain characters, split where highlights begin and end. */
function TextRun({ text, start, marks }: { text: string; start: number; marks?: Marks }) {
  if (!marks || marks.ranges.length === 0) return <span data-start={start}>{text}</span>;
  const end = start + text.length;
  const cuts = new Set([start, end]);
  for (const r of marks.ranges) {
    if (r.start > start && r.start < end) cuts.add(r.start);
    if (r.end > start && r.end < end) cuts.add(r.end);
  }
  const points = [...cuts].sort((a, b) => a - b);
  return (
    <>
      {points.slice(0, -1).map((s, i) => {
        const e = points[i + 1];
        const piece = text.slice(s - start, e - start);
        return hit(marks.ranges, s, e) ? (
          <mark key={s} data-start={s} title="Tap to remove this highlight" onClick={() => marks.onRemove(s)} className={markClass}>
            {piece}
          </mark>
        ) : (
          <span key={s} data-start={s}>{piece}</span>
        );
      })}
    </>
  );
}

/** Tokens inside notation (an exponent or a root): no offsets of their own. */
function innerNodes(tokens: MathToken[]): ReactNode {
  return tokens.map((t, i) => {
    if (t.kind === "text" || t.kind === "symbol") return <Fragment key={i}>{t.text}</Fragment>;
    if (t.kind === "sup") return <sup key={i}>{innerNodes(t.inner)}</sup>;
    return <Root key={i}>{innerNodes(t.inner)}</Root>;
  });
}

function Root({ children }: { children: ReactNode }) {
  const t = useT();
  return (
    <span className="whitespace-nowrap">
      <span aria-hidden>√</span>
      <span className="sr-only">{t("question.sqrtOf")} </span>
      <span className="border-t border-current pt-px">{children}</span>
    </span>
  );
}

function Atom({ token, marks }: { token: Exclude<MathToken, { kind: "text" }>; marks?: Marks }) {
  const body =
    token.kind === "symbol" ? token.text : token.kind === "sup" ? <sup>{innerNodes(token.inner)}</sup> : <Root>{innerNodes(token.inner)}</Root>;
  const on = marks && hit(marks.ranges, token.start, token.end);
  return on ? (
    <mark data-start={token.start} data-end={token.end} dir="ltr" onClick={() => marks.onRemove(token.start)} className={markClass}>
      {body}
    </mark>
  ) : (
    // Notation stays left to right inside Arabic text (WS1).
    <span data-start={token.start} data-end={token.end} dir="ltr">{body}</span>
  );
}

function Inline({ run, math, marks }: { run: Run; math?: boolean; marks?: Marks }) {
  if (!math) return <TextRun text={run.text} start={run.start} marks={marks} />;
  return (
    <>
      {mathTokens(run.text, run.start).map((t) =>
        t.kind === "text" ? <TextRun key={t.start} text={t.text} start={t.start} marks={marks} /> : <Atom key={t.start} token={t} marks={marks} />,
      )}
    </>
  );
}

export function RichText({
  text,
  math,
  ranges,
  onRemove,
  className,
  id,
  field,
  inline,
}: {
  text: string;
  /** One line of text inside other text (an answer choice): no block layout. */
  inline?: boolean;
  math?: boolean;
  ranges?: Range[];
  onRemove?: (at: number) => void;
  className?: string;
  id?: string;
  field?: string;
}) {
  const blocks = useMemo(() => parseBlocks(text), [text]);
  const marks = ranges && onRemove ? { ranges, onRemove } : undefined;
  const run = (r: Run) => <Inline run={r} math={math} marks={marks} />;
  if (inline) return <span id={id} className={`whitespace-pre-wrap ${className ?? ""}`}>{run({ text, start: 0 })}</span>;
  return (
    <div id={id} data-field={field} className={`flex flex-col gap-3 ${className ?? ""}`}>
      {blocks.map((b, i) => {
        if (b.kind === "paragraph")
          return (
            <p key={i} className="whitespace-pre-wrap">
              {b.lines.map((line, j) => (
                <Fragment key={line.start}>
                  {j > 0 && <br />}
                  {run(line)}
                </Fragment>
              ))}
            </p>
          );
        if (b.kind === "heading") return <p key={i} className="font-semibold">{run(b.run)}</p>;
        if (b.kind === "list")
          return (
            <ul key={i} className="flex list-disc flex-col gap-1.5 ps-6">
              {b.items.map((it) => <li key={it.start}>{run(it)}</li>)}
            </ul>
          );
        return (
          <div key={i} className="overflow-x-auto">
            <table className="w-full border-collapse text-start tabular-nums">
              {b.header && (
                <thead>
                  <tr>
                    {b.header.map((c) => (
                      <th key={c.start} scope="col" className="border border-border bg-card px-3 py-2 align-bottom font-semibold">
                        {run(c)}
                      </th>
                    ))}
                  </tr>
                </thead>
              )}
              <tbody>
                {b.rows.map((row, r) => (
                  <tr key={r}>
                    {row.map((c, k) =>
                      // A blank top-left cell means the first column names each row.
                      k === 0 && b.header?.[0]?.text === "" ? (
                        <th key={c.start} scope="row" className="border border-border bg-card px-3 py-2 align-top font-semibold">{run(c)}</th>
                      ) : (
                        <td key={c.start} className="border border-border px-3 py-2 align-top">{run(c)}</td>
                      ),
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
}
