"use client";

// The AI lab (Rasikh B11): glass-box tools for the AI subject. Everything here runs on the
// pupil's device: no AI service is called, nothing is sent to the server and nothing is stored,
// so it is safe for every age. Works with a pencil, a finger, a mouse or a keyboard.
// Activities and standards: content/curriculum/ai/. Thin UI until B12's components land.

import { useMemo, useRef, useState, type PointerEvent } from "react";
import { Button, Card, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { commonestMistake, evaluate, predict, rasterize, split, type Example, type Prediction, type Stroke } from "@/lib/ai-lab/sketch";
import { generate, nextWords, train } from "@/lib/ai-lab/ngram";

export default function AiLab() {
  const t = useT();
  useTabTitle(t("b11.title"));
  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-2">
        <h1 className="font-display text-4xl">{t("b11.title")}</h1>
        <p className="text-muted-foreground">{t("b11.onDevice")}</p>
      </header>
      <TeachTheMachine />
      <NextWordMachine />
    </div>
  );
}

function TeachTheMachine() {
  const t = useT();
  const canvas = useRef<HTMLCanvasElement>(null);
  const [strokes, setStrokes] = useState<Stroke[]>([]);
  const drawing = useRef(false);
  const [labels, setLabels] = useState<string[]>([t("b11.teach.defaultA"), t("b11.teach.defaultB")]);
  const [examples, setExamples] = useState<Example[]>([]);
  const [guess, setGuess] = useState<Prediction | null>(null);

  const point = (e: PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };
  const redraw = (all: Stroke[]) => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx || !canvas.current) return;
    ctx.clearRect(0, 0, canvas.current.width, canvas.current.height);
    ctx.lineWidth = 6;
    ctx.lineCap = "round";
    ctx.strokeStyle = "currentColor";
    for (const s of all) {
      ctx.beginPath();
      s.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
      ctx.stroke();
    }
  };
  const down = (e: PointerEvent<HTMLCanvasElement>) => {
    drawing.current = true;
    e.currentTarget.setPointerCapture(e.pointerId);
    const next = [...strokes, [point(e)]];
    setStrokes(next);
    redraw(next);
  };
  const move = (e: PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    const next = strokes.slice();
    next[next.length - 1] = [...next[next.length - 1], point(e)];
    setStrokes(next);
    redraw(next);
  };
  const clear = () => {
    setStrokes([]);
    setGuess(null);
    redraw([]);
  };
  const add = (label: string) => {
    if (strokes.length === 0) return;
    setExamples([...examples, { label, vector: rasterize(strokes) }]);
    clear();
  };
  const check = () => strokes.length && setGuess(predict(examples, rasterize(strokes)));
  const test = useMemo(() => {
    const s = split(examples);
    return s.test.length ? evaluate(s.train, s.test) : null;
  }, [examples]);
  const mistake = test ? commonestMistake(test) : null;

  return (
    <Card className="flex flex-col gap-4">
      <h2 className="text-2xl">{t("b11.teach.title")}</h2>
      <p className="text-muted-foreground">{t("b11.teach.how")}</p>
      <div className="flex flex-wrap gap-2">
        {labels.map((l, i) => (
          <label key={i} className="flex flex-col text-sm">
            {t("b11.teach.groupName", { n: i + 1 })}
            <input className="rounded border px-2 py-1" value={l}
              onChange={(e) => setLabels(labels.map((x, j) => (j === i ? e.target.value : x)))} />
          </label>
        ))}
      </div>
      <canvas ref={canvas} width={280} height={280} role="img" aria-label={t("b11.teach.canvas")}
        className="touch-none rounded border bg-background" onPointerDown={down} onPointerMove={move}
        onPointerUp={() => (drawing.current = false)} onPointerCancel={() => (drawing.current = false)} />
      <div className="flex flex-wrap gap-2">
        {labels.map((l, i) => (
          <Button key={i} onClick={() => add(l)} disabled={!strokes.length || !l.trim()}>
            {t("b11.teach.addTo", { group: l })}
          </Button>
        ))}
        <Button onClick={check} disabled={!strokes.length || examples.length === 0}>{t("b11.teach.guess")}</Button>
        <Button onClick={clear}>{t("b11.teach.clear")}</Button>
      </div>
      <p aria-live="polite">{t("b11.teach.count", { n: examples.length })}</p>
      {guess?.label && (
        <div aria-live="polite" className="flex flex-col gap-1">
          <p className="text-xl">{t("b11.teach.itThinks", { label: guess.label, votes: Math.round(guess.confidence * guess.neighbours.length), of: guess.neighbours.length })}</p>
          <p className="text-muted-foreground">{t("b11.teach.why", { labels: guess.neighbours.map((n) => `${n.label} #${n.index + 1}`).join(", ") })}</p>
        </div>
      )}
      {test && (
        <p>
          {t("b11.teach.score", { n: test.outOfTen })}{" "}
          {mistake ? t("b11.teach.mixesUp", { actual: mistake.actual, predicted: mistake.predicted }) : t("b11.teach.noMistakes")}
        </p>
      )}
    </Card>
  );
}

function NextWordMachine() {
  const t = useT();
  const [text, setText] = useState("");
  const [after, setAfter] = useState("");
  const [seed, setSeed] = useState(1);
  const model = useMemo(() => train(text), [text]);
  const options = nextWords(model, after.trim() ? after : null).slice(0, 8);
  const sample = useMemo(() => {
    let s = seed;
    const rand = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    return generate(model, 12, rand).join(" ");
  }, [model, seed]);
  return (
    <Card className="flex flex-col gap-4">
      <h2 className="text-2xl">{t("b11.words.title")}</h2>
      <p className="text-muted-foreground">{t("b11.words.how")}</p>
      <label className="flex flex-col gap-1">
        {t("b11.words.sentences")}
        <textarea dir="auto" rows={5} className="rounded border p-2" value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1">
        {t("b11.words.after")}
        <input dir="auto" className="rounded border px-2 py-1" value={after} onChange={(e) => setAfter(e.target.value)} />
      </label>
      {options.length > 0 ? (
        <table className="w-full text-start">
          <thead><tr><th className="text-start">{t("b11.words.word")}</th><th className="text-start">{t("b11.words.chance")}</th></tr></thead>
          <tbody>
            {options.map((o) => (
              <tr key={o.word}><td dir="auto">{o.word}</td><td>{Math.round(o.probability * 100)}%</td></tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="text-muted-foreground">{t("b11.words.none")}</p>
      )}
      <div className="flex flex-col gap-2">
        <Button onClick={() => setSeed(seed + 1)} disabled={model.sentences === 0}>{t("b11.words.generate")}</Button>
        {model.sentences > 0 && <p dir="auto" className="text-xl">{sample}</p>}
        <p className="text-muted-foreground">{t("b11.words.question")}</p>
      </div>
    </Card>
  );
}
