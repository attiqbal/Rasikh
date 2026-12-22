"use client";

// AI lab, data studio (B11): a table the class types or pastes, its averages and the values far
// from the rest, on this device only. See lib/ai-lab/data.ts.

import { useMemo, useState } from "react";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { column, counts, numericColumns, parseTable, PRACTICE, round2, summarise, withoutOutliers } from "@/lib/ai-lab/data";

const W = 560, H = 120, PAD = 24;

function DotPlot({ values, outliers, mean, median, label }: { values: number[]; outliers: number[]; mean: number; median: number; label: string }) {
  const t = useT();
  const min = Math.min(...values), max = Math.max(...values);
  const x = (v: number) => (max === min ? W / 2 : PAD + ((v - min) / (max - min)) * (W - 2 * PAD));
  const seen = new Map<number, number>();
  return (
    <div dir="ltr">
    <svg role="img" aria-label={label} viewBox={`0 0 ${W} ${H}`} className="w-full max-w-2xl">
      <line x1={PAD} x2={W - PAD} y1={H - 20} y2={H - 20} className="stroke-muted-foreground" />
      <text x={PAD} y={H - 4} fontSize="11" className="fill-muted-foreground">{round2(min)}</text>
      <text x={W - PAD} y={H - 4} fontSize="11" textAnchor="end" className="fill-muted-foreground">{round2(max)}</text>
      <line x1={x(mean)} x2={x(mean)} y1={8} y2={H - 20} strokeDasharray="4 3" className="stroke-primary" />
      <text x={x(mean)} y={8} fontSize="11" textAnchor="middle" className="fill-primary">{t("b11.data.meanMark")}</text>
      <line x1={x(median)} x2={x(median)} y1={20} y2={H - 20} className="stroke-heading" />
      <text x={x(median)} y={20} fontSize="11" textAnchor="middle" className="fill-heading">{t("b11.data.medianMark")}</text>
      {values.map((v, i) => {
        const stack = seen.get(v) ?? 0;
        seen.set(v, stack + 1);
        const cy = H - 30 - stack * 10;
        return outliers.includes(v)
          ? <rect key={i} x={x(v) - 5} y={cy - 5} width={10} height={10} className="fill-danger" />
          : <circle key={i} cx={x(v)} cy={cy} r={4.5} className="fill-foreground" />;
      })}
    </svg>
    </div>
  );
}

export function DataStudio() {
  const t = useT();
  const locale = useLocale();
  const lang = locale === "ar" ? "ar" : "en";
  const [text, setText] = useState(PRACTICE[lang][0].text);
  const table = useMemo(() => parseTable(text), [text]);
  const nums = numericColumns(table);
  const words = table.headers.map((_, i) => i).filter((i) => !nums.includes(i));
  const [num, setNum] = useState<number | null>(null);
  const [word, setWord] = useState<number | null>(null);
  const [leaveOut, setLeaveOut] = useState(false);
  const col = num !== null && nums.includes(num) ? num : nums[0] ?? null;
  const wcol = word !== null && words.includes(word) ? word : words.find((i) => counts(table, i).length < table.rows.length) ?? null;
  const all = col === null ? [] : column(table, col);
  const values = leaveOut ? withoutOutliers(all) : all;
  const s = summarise(values);
  const full = summarise(all);
  const bars = wcol === null ? [] : counts(table, wcol).slice(0, 10);
  const top = Math.max(1, ...bars.map((b) => b.n));

  return (
    <Surface className="flex flex-col gap-4 p-6">
      <h2 className="text-2xl">{t("b11.data.title")}</h2>
      <p className="text-muted-foreground">{t("b11.data.how")}</p>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm">{t("b11.data.practice")}</span>
        {PRACTICE[lang].map((p) => (
          <Btn key={p.key} tone="outline" onClick={() => { setText(p.text); setNum(null); setWord(null); setLeaveOut(false); }}>
            {t(`b11.data.set.${p.key}`)}
          </Btn>
        ))}
        <Btn tone="quiet" onClick={() => { setText(""); setNum(null); setWord(null); }}>{t("b11.data.empty")}</Btn>
      </div>
      <label className="flex flex-col gap-1">
        {t("b11.data.table")}
        <textarea dir="auto" rows={6} className="rounded border p-2 font-mono text-sm" value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      <p className="text-sm text-muted-foreground">{t("b11.data.tableHint")}</p>
      {table.rows.length > 0 && (
        <div className="max-h-64 overflow-auto">
          <table className="w-full text-start text-sm">
            <thead><tr>{table.headers.map((h, i) => <th key={i} className="border-b p-1 text-start">{h}</th>)}</tr></thead>
            <tbody>
              {table.rows.slice(0, 40).map((r, i) => (
                <tr key={i}>{r.map((c, j) => <td key={j} dir="auto" className="border-b p-1">{c}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {col !== null && s && full ? (
        <section className="flex flex-col gap-3" aria-labelledby="b11-data-numbers">
          <h3 id="b11-data-numbers" className="text-xl">{t("b11.data.numbers")}</h3>
          <label className="flex flex-col gap-1 text-sm">
            {t("b11.data.column")}
            <select className="target w-fit rounded border px-2 py-1" value={col} onChange={(e) => setNum(Number(e.target.value))}>
              {nums.map((i) => <option key={i} value={i}>{table.headers[i]}</option>)}
            </select>
          </label>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-1 sm:grid-cols-3">
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.count")}</dt><dd className="text-lg">{s.n}</dd></div>
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.mean")}</dt><dd className="text-lg">{round2(s.mean)}</dd></div>
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.median")}</dt><dd className="text-lg">{round2(s.median)}</dd></div>
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.smallest")}</dt><dd className="text-lg">{round2(s.min)}</dd></div>
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.largest")}</dt><dd className="text-lg">{round2(s.max)}</dd></div>
            <div><dt className="text-sm text-muted-foreground">{t("b11.data.farOff")}</dt><dd className="text-lg">{full.outliers.length ? full.outliers.map(round2).join(", ") : t("b11.data.none")}</dd></div>
          </dl>
          <DotPlot values={values} outliers={leaveOut ? [] : full.outliers} mean={s.mean} median={s.median}
            label={t("b11.data.plot", { column: table.headers[col], mean: round2(s.mean), median: round2(s.median) })} />
          <p className="text-sm text-muted-foreground">{t("b11.data.key")}</p>
          {full.outliers.length > 0 && (
            <label className="flex min-h-11 items-center gap-2">
              <input type="checkbox" className="size-5" checked={leaveOut} onChange={(e) => setLeaveOut(e.target.checked)} />
              {t("b11.data.leaveOut")}
            </label>
          )}
          {leaveOut && <p>{t("b11.data.moved", { before: round2(full.mean), after: round2(s.mean), mBefore: round2(full.median), mAfter: round2(s.median) })}</p>}
          <p className="font-semibold">{t("b11.data.question")}</p>
        </section>
      ) : table.rows.length > 0 ? <p className="text-muted-foreground">{t("b11.data.noNumbers")}</p> : null}
      {wcol !== null && bars.length > 0 && (
        <section className="flex flex-col gap-2" aria-labelledby="b11-data-words">
          <h3 id="b11-data-words" className="text-xl">{t("b11.data.words")}</h3>
          <label className="flex flex-col gap-1 text-sm">
            {t("b11.data.column")}
            <select className="target w-fit rounded border px-2 py-1" value={wcol} onChange={(e) => setWord(Number(e.target.value))}>
              {words.map((i) => <option key={i} value={i}>{table.headers[i]}</option>)}
            </select>
          </label>
          <ul className="flex flex-col gap-1">
            {bars.map((b) => (
              <li key={b.value} className="flex items-center gap-2">
                <span dir="auto" className="w-28 shrink-0 truncate">{b.value}</span>
                <span aria-hidden className="h-5 rounded-sm bg-primary" style={{ width: `${(b.n / top) * 60}%` }} />
                <span>{b.n}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </Surface>
  );
}
