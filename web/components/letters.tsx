"use client";

// Letter formation for KG to Grade 3 (Rasikh B2, item 30). The pupil traces over a large grey
// letter with a pen or finger; on "Check" the device compares the ink with the letter's shape and
// says one kind sentence. That guidance is never stored, marked or reported. The latest try per
// letter is kept so the teacher can see how the pupil forms it (each look is logged).

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { Check } from "lucide-react";
import { ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { InkCanvas } from "@/components/ui/ink-canvas";
import { PupilPages } from "@/components/b2-ink";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { newInkDocument, packInk, unpackInk, visibleStrokes, type InkDocument } from "@/lib/ink";
import { feedback, LETTERS, letterByCode, resample, type Feedback, type Letter, type Mask } from "@/lib/letters";
import { inkApi, type InkSummary } from "@/lib/lessons";

const BOX = 320; // the tracing area, in CSS px and ink units
const CELL = 5; // one mask cell, in px
const GLYPH_PX = 240;

const blank = (l: Letter) => newInkDocument({
  id: `letter-${l.code}`, width: BOX, height: BOX, dir: l.lang === "ar" ? "rtl" : "ltr", lang: l.lang,
});

/** The letter's shape as a grid, drawn with the same font the pupil traces over. */
function maskOf(l: Letter, font: string): Mask | null {
  const c = document.createElement("canvas");
  c.width = BOX; c.height = BOX;
  const ctx = c.getContext("2d");
  if (!ctx) return null;
  ctx.font = `${GLYPH_PX}px ${font}`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.direction = l.lang === "ar" ? "rtl" : "ltr";
  ctx.fillText(l.glyph, BOX / 2, BOX / 2);
  const px = ctx.getImageData(0, 0, BOX, BOX).data;
  const w = BOX / CELL;
  const on = new Array<boolean>(w * w).fill(false);
  for (let y = 0; y < BOX; y++) for (let x = 0; x < BOX; x++) {
    if (px[(y * BOX + x) * 4 + 3] > 96) on[Math.floor(y / CELL) * w + Math.floor(x / CELL)] = true;
  }
  return { w, h: w, on };
}

function Glyph({ l, font }: { l: Letter; font: string }) {
  return (
    <svg viewBox={`0 0 ${BOX} ${BOX}`} width={BOX} height={BOX} className="text-muted-foreground opacity-25">
      <text x={BOX / 2} y={BOX / 2} textAnchor="middle" dominantBaseline="central" fontSize={GLYPH_PX}
        fontFamily={font} fill="currentColor" direction={l.lang === "ar" ? "rtl" : "ltr"}>{l.glyph}</text>
    </svg>
  );
}

function Tracer({ classId, letter, onSaved }: { classId: string; letter: Letter; onSaved: (s: InkSummary) => void }) {
  const t = useT();
  const ref = useRef<HTMLDivElement>(null);
  const [doc, setDoc] = useState<InkDocument>(() => blank(letter));
  const [said, setSaid] = useState<Feedback | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [font, setFont] = useState("sans-serif");
  useEffect(() => {
    if (ref.current) setFont(getComputedStyle(ref.current).fontFamily || "sans-serif");
    setDoc(blank(letter)); setSaid(null); setError(null);
    inkApi.myLetter(classId, letter.code).then((p) => setDoc(unpackInk(p.ink)), () => {});
  }, [classId, letter]);
  const mask = useMemo(() => (typeof document === "undefined" ? null : maskOf(letter, font)), [letter, font]);
  const count = visibleStrokes(doc).length;

  async function check() {
    setError(null);
    if (mask) {
      const pts = visibleStrokes(doc).flatMap((s) => resample(s.points, CELL / 2)).map((p) => ({ x: p.x / CELL, y: p.y / CELL }));
      setSaid(feedback(mask, pts));
    }
    try { onSaved(await inkApi.saveLetter(classId, letter.code, packInk(doc))); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  return (
    <div ref={ref} lang={letter.lang} className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">
        {t("b2.letters.how")}
        {letter.dots ? ` ${t(`b2.letters.dots.${letter.dots.where}`, { n: letter.dots.n })}` : ""}
      </p>
      <div style={{ maxWidth: BOX }}>
        <InkCanvas key={`${letter.code}-${doc.id}`} value={doc} onChange={(d) => { setDoc(d); setSaid(null); }}
          label={t("b2.letters.canvas", { letter: letter.glyph })} height={BOX} underlay={<Glyph l={letter} font={font} />} />
      </div>
      <div className="flex flex-wrap gap-2">
        <Btn onClick={check} disabled={count === 0}>{t("b2.letters.check")}</Btn>
        <Btn tone="outline" onClick={() => { setDoc({ ...blank(letter), id: `letter-${letter.code}-${Date.now()}` }); setSaid(null); }}>
          {t("b2.letters.again")}
        </Btn>
      </div>
      <ErrorNote message={error} />
      <LiveStatus>{said && <p className="text-lg font-semibold text-heading">{t(`b2.letters.say.${said.say}`)}</p>}</LiveStatus>
    </div>
  );
}

export function LetterPractice({ classId }: { classId: string }) {
  const t = useT();
  const locale = useLocale();
  const [state, setState] = useState<{ open: boolean; letters: InkSummary[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [script, setScript] = useState<"ar" | "en">(locale);
  const [chosen, setChosen] = useState<Letter | null>(null);
  useEffect(() => {
    inkApi.myLetters(classId).then(setState, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [classId, t]);
  if (error) return <ErrorNote message={error} />;
  if (!state) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  if (!state.open) return <p className="text-muted-foreground">{t("b2.letters.closed")}</p>;
  const tried = new Set(state.letters.map((l) => l.ref));
  return (
    <div className="flex flex-col gap-4">
      <div className="flex gap-2" role="group" aria-label={t("b2.letters.script")}>
        {(["ar", "en"] as const).map((s) => (
          <Btn key={s} tone={script === s ? "primary" : "outline"} aria-pressed={script === s}
            onClick={() => { setScript(s); setChosen(null); }}>
            {t(`b2.letters.scripts.${s}`)}
          </Btn>
        ))}
      </div>
      <ul className="flex flex-wrap gap-2" dir={script === "ar" ? "rtl" : "ltr"} aria-label={t("b2.letters.choose")}>
        {LETTERS.filter((l) => l.lang === script).map((l) => (
          <li key={l.code}>
            <button type="button" lang={l.lang} aria-pressed={chosen?.code === l.code}
              aria-label={tried.has(l.code) ? t("b2.letters.triedLabel", { letter: l.glyph }) : l.glyph}
              onClick={() => setChosen(l)}
              className={`target relative flex size-14 items-center justify-center rounded-xl border text-3xl ${chosen?.code === l.code ? "border-primary bg-primary/10" : "border-border"}`}>
              {l.glyph}
              {tried.has(l.code) && <Check aria-hidden className="absolute -end-1 -top-1 size-4 text-primary" />}
            </button>
          </li>
        ))}
      </ul>
      {chosen && (
        <Surface className="rounded-2xl p-5">
          <Tracer classId={classId} letter={chosen}
            onSaved={(s) => setState((st) => st && { ...st, letters: [...st.letters.filter((l) => l.ref !== s.ref), s] })} />
        </Surface>
      )}
    </div>
  );
}

/** A link on the pupil's home page, only where the class's grade has letter practice. */
export function LettersCard({ classId }: { classId: string }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  useEffect(() => { inkApi.myLetters(classId).then((s) => setOpen(s.open), () => setOpen(false)); }, [classId]);
  if (!open) return null;
  return (
    <Surface className="flex flex-wrap items-center justify-between gap-3 rounded-2xl p-5">
      <span className="flex flex-col">
        <span className="font-semibold text-heading">{t("b2.letters.title")}</span>
        <span className="text-sm text-muted-foreground">{t("b2.letters.cardNote")}</span>
      </span>
      <Link href={`/app/pupil/letters/${classId}`} className="target inline-flex items-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        {t("b2.letters.start")}
      </Link>
    </Surface>
  );
}

/** The teacher's view of the class's letter tries (only where the grade has letter practice). */
export function ClassLetters({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const [items, setItems] = useState<InkSummary[] | null>(null);
  useEffect(() => { inkApi.classLetters(classId).then(setItems, () => setItems(null)); }, [classId]);
  if (!items) return null;
  return (
    <Surface className="flex flex-col gap-3 rounded-2xl p-5">
      <h3 className="font-semibold text-heading">{t("b2.letters.teacherTitle")}</h3>
      <p className="text-sm text-muted-foreground">{t("b2.letters.teacherNote")}</p>
      <PupilPages items={items} names={names} sectionLabel={(r) => letterByCode(r)?.glyph ?? r}
        open={async (pupil, code) => unpackInk((await inkApi.pupilLetter(classId, pupil, code)).ink)} />
    </Surface>
  );
}
