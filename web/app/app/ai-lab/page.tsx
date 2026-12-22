"use client";

// The AI lab (Rasikh B11): glass-box tools for the AI subject. Everything here runs on the
// pupil's device: no AI service is called, nothing is sent to the server and nothing is stored,
// so it is safe for every age. Works with a pencil, a finger, a mouse or a keyboard.
// Activities and standards: content/curriculum/ai/. Built on B12's components and ink canvas.

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useTabTitle } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { InkCanvas } from "@/components/ui/ink-canvas";
import { useLocale, useT } from "@/components/i18n-provider";
import { newInkDocument, type InkDocument } from "@/lib/ink";
import { commonestMistake, evaluate, predict, rasterize, split, strokesFromInk, type Example, type Prediction } from "@/lib/ai-lab/sketch";
import { generate, nextWords, train } from "@/lib/ai-lab/ngram";
import { DataStudio } from "@/components/ai-lab/data-studio";
import { TruthDetective } from "@/components/ai-lab/truth-detective";
import { schoolsApi } from "@/lib/schools";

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
      <DataStudio />
      <TruthDetective />
      <PromptStudioLinks />
    </div>
  );
}

// The prompt studio calls a real model, so it lives on its own page per class, behind the
// server's checks (B9's permission; Grade 8 and up for pupils). This page itself sends nothing.
function PromptStudioLinks() {
  const t = useT();
  const [classes, setClasses] = useState<{ id: string; name: string }[]>([]);
  useEffect(() => {
    schoolsApi.me().then((me) => setClasses((me.pupil?.classes ?? []).filter((c) => c.grade >= 8)), () => setClasses([]));
  }, []);
  if (classes.length === 0) return null;
  return (
    <Surface className="flex flex-col gap-3 rounded-2xl p-5">
      <h2 className="text-2xl font-semibold text-heading">{t("b11.prompts.title")}</h2>
      <p className="text-muted-foreground">{t("b11.prompts.linkNote")}</p>
      <ul className="flex flex-wrap gap-2">
        {classes.map((c) => (
          <li key={c.id}><Link href={`/app/ai-lab/prompts/${c.id}`} className="target inline-flex items-center rounded-full border px-4 underline">{t("b11.prompts.openFor", { name: c.name })}</Link></li>
        ))}
      </ul>
    </Surface>
  );
}

function freshInk(locale: string): InkDocument {
  return newInkDocument({ id: `ai-lab-${Date.now()}`, width: 600, height: 400, dir: locale === "ar" ? "rtl" : "ltr", lang: locale, background: "blank" });
}

function TeachTheMachine() {
  const t = useT();
  const locale = useLocale();
  // Kept in memory only: the AI lab stores nothing.
  const [ink, setInk] = useState<InkDocument>(() => freshInk(locale));
  const strokes = strokesFromInk(ink);
  const [labels, setLabels] = useState<string[]>([t("b11.teach.defaultA"), t("b11.teach.defaultB")]);
  const [examples, setExamples] = useState<Example[]>([]);
  const [guess, setGuess] = useState<Prediction | null>(null);

  const clear = () => {
    setInk(freshInk(locale));
    setGuess(null);
  };
  const add = (label: string) => {
    if (strokes.length === 0) return;
    setExamples([...examples, { label, vector: rasterize(strokes) }]);
    clear();
  };
  const check = () => {
    if (strokes.length) setGuess(predict(examples, rasterize(strokes)));
  };
  const test = useMemo(() => {
    const s = split(examples);
    return s.test.length ? evaluate(s.train, s.test) : null;
  }, [examples]);
  const mistake = test ? commonestMistake(test) : null;

  return (
    <Surface className="flex flex-col gap-4 p-6">
      <h2 className="text-2xl">{t("b11.teach.title")}</h2>
      <p className="text-muted-foreground">{t("b11.teach.how")}</p>
      <div className="flex flex-wrap gap-2">
        {labels.map((l, i) => (
          <label key={i} className="flex flex-col text-sm">
            {t("b11.teach.groupName", { n: i + 1 })}
            <input className="target rounded border px-2 py-1" value={l}
              onChange={(e) => setLabels(labels.map((x, j) => (j === i ? e.target.value : x)))} />
          </label>
        ))}
      </div>
      <InkCanvas value={ink} onChange={setInk} label={t("b11.teach.canvas")} height={320} />
      <div className="flex flex-wrap gap-2">
        {labels.map((l, i) => (
          <Btn key={i} onClick={() => add(l)} disabled={!strokes.length || !l.trim()}>
            {t("b11.teach.addTo", { group: l })}
          </Btn>
        ))}
        <Btn tone="outline" onClick={check} disabled={!strokes.length || examples.length === 0}>{t("b11.teach.guess")}</Btn>
        <Btn tone="quiet" onClick={clear}>{t("b11.teach.clear")}</Btn>
      </div>
      <LiveStatus>{t("b11.teach.count", { n: examples.length })}</LiveStatus>
      <p aria-hidden="true">{t("b11.teach.count", { n: examples.length })}</p>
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
    </Surface>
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
    <Surface className="flex flex-col gap-4 p-6">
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
        <Btn onClick={() => setSeed(seed + 1)} disabled={model.sentences === 0}>{t("b11.words.generate")}</Btn>
        {model.sentences > 0 && <p dir="auto" className="text-xl">{sample}</p>}
        <p className="text-muted-foreground">{t("b11.words.question")}</p>
      </div>
    </Surface>
  );
}
