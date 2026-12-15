// Handwriting recognition adapter (B12). Turns ink into candidate text for the pupil to confirm.
//
// Rules (BUILD_2031.md "Tablet and pencil first", CLAUDE.md invariant 1):
// - Recognition never marks anything. A Recognition has candidates only, no score, no
//   correct/incorrect. Whoever marks (deterministic code or a teacher) uses the CONFIRMED text.
// - The pupil (or, in supervised checks, the teacher) confirms or corrects the text before it is
//   used. An unconfirmed recognition is never submitted as an answer.
// - On the device. Pupils' handwriting never leaves the device for recognition: only adapters
//   with onDevice === true are allowed for pupils. A staff-only cloud adapter would need a school
//   setting and a processor agreement (B0), and does not exist yet.
// - Versioned: adapter id and version travel with every transcript (invariant 3 spirit).
import type { InkDocument, InkStroke } from "./ink.ts";
import { visibleStrokes } from "./ink.ts";

export type HandwritingHint = "text" | "maths" | "arabicLetter" | "digits";

export type RecogniseRequest = {
  /** BCP 47 language of the task, for example "ar" or "en". */
  lang: string;
  hint: HandwritingHint;
  /** At most this many alternatives. */
  alternatives?: number;
};

export type Candidate = { text: string };

export type Recognition = {
  adapterId: string;
  adapterVersion: string;
  lang: string;
  hint: HandwritingHint;
  /** Best first. Empty when nothing could be read: the pupil types instead. */
  candidates: Candidate[];
  status: "unconfirmed";
};

/** What other streams store next to the ink: text the person actually confirmed. */
export type ConfirmedTranscript = {
  inkId: string;
  text: string;
  lang: string;
  /** "recognised" if the pupil accepted a candidate unchanged, "corrected" if they edited it, "typed" if no recognition was used. */
  source: "recognised" | "corrected" | "typed";
  confirmedBy: "pupil" | "teacher";
  confirmedAt: string;
  adapterId: string | null;
  adapterVersion: string | null;
};

export interface HandwritingAdapter {
  readonly id: string;
  readonly version: string;
  /** True only if the strokes are processed on this device and never sent anywhere. */
  readonly onDevice: boolean;
  supports(lang: string, hint: HandwritingHint): Promise<boolean>;
  recognise(strokes: InkStroke[], req: RecogniseRequest): Promise<Recognition>;
}

export type Audience = "pupil" | "staff";

/** Pick the first adapter allowed for this audience that supports the language. Null means "type instead". */
export async function chooseAdapter(
  adapters: HandwritingAdapter[],
  lang: string,
  hint: HandwritingHint,
  audience: Audience,
  allowCloudForStaff = false,
): Promise<HandwritingAdapter | null> {
  for (const a of adapters) {
    if (!a.onDevice && (audience === "pupil" || !allowCloudForStaff)) continue;
    if (await a.supports(lang, hint)) return a;
  }
  return null;
}

export async function recogniseInk(adapter: HandwritingAdapter, doc: InkDocument, req: RecogniseRequest): Promise<Recognition> {
  const strokes = visibleStrokes(doc);
  if (strokes.length === 0) return emptyRecognition(adapter, req);
  const r = await adapter.recognise(strokes, req);
  // Defence in depth: whatever an adapter returns, only text candidates pass through.
  return {
    adapterId: adapter.id,
    adapterVersion: adapter.version,
    lang: req.lang,
    hint: req.hint,
    candidates: r.candidates.filter((c) => typeof c.text === "string" && c.text.trim()).map((c) => ({ text: c.text })),
    status: "unconfirmed",
  };
}

export function emptyRecognition(adapter: Pick<HandwritingAdapter, "id" | "version">, req: RecogniseRequest): Recognition {
  return { adapterId: adapter.id, adapterVersion: adapter.version, lang: req.lang, hint: req.hint, candidates: [], status: "unconfirmed" };
}

/** Build the transcript once the person has confirmed or edited the text. */
export function confirmTranscript(opts: {
  inkId: string;
  recognition: Recognition | null;
  finalText: string;
  lang: string;
  confirmedBy: "pupil" | "teacher";
  now?: Date;
}): ConfirmedTranscript {
  const text = opts.finalText.trim();
  if (!text) throw new Error("confirmTranscript: empty text");
  const r = opts.recognition;
  const source = !r ? "typed" : r.candidates[0]?.text.trim() === text ? "recognised" : "corrected";
  return {
    inkId: opts.inkId,
    text,
    lang: opts.lang,
    source,
    confirmedBy: opts.confirmedBy,
    confirmedAt: (opts.now ?? new Date()).toISOString(),
    adapterId: r?.adapterId ?? null,
    adapterVersion: r?.adapterVersion ?? null,
  };
}

// ---------------------------------------------------------------------------------------------
// Browser adapter: the Handwriting Recognition API (navigator.createHandwritingRecognizer), which
// runs on the device (ChromeOS, Android Chrome). Where it is missing, there is no adapter and the
// pupil types or uses voice. Typed loosely because the API is not in TypeScript's DOM library.

type BrowserRecognizer = {
  startDrawing(hints: Record<string, unknown>): {
    addStroke(s: unknown): void;
    getPrediction(): Promise<{ text: string }[]>;
    clear(): void;
  };
  finish(): void;
};
type BrowserStrokeCtor = new () => { addPoint(p: { x: number; y: number; t: number }): void };
type HandwritingNavigator = {
  queryHandwritingRecognizer?: (c: { languages: string[] }) => Promise<unknown>;
  createHandwritingRecognizer?: (c: { languages: string[] }) => Promise<BrowserRecognizer>;
};

export const BROWSER_ADAPTER_ID = "browser-handwriting";
export const BROWSER_ADAPTER_VERSION = "1";

export function browserHandwritingAdapter(nav: HandwritingNavigator | undefined, StrokeCtor: BrowserStrokeCtor | undefined): HandwritingAdapter | null {
  if (!nav?.createHandwritingRecognizer || !StrokeCtor) return null;
  const create = nav.createHandwritingRecognizer.bind(nav);
  return {
    id: BROWSER_ADAPTER_ID,
    version: BROWSER_ADAPTER_VERSION,
    onDevice: true,
    async supports(lang) {
      try {
        if (nav.queryHandwritingRecognizer) return Boolean(await nav.queryHandwritingRecognizer({ languages: [lang] }));
        return true;
      } catch {
        return false;
      }
    },
    async recognise(strokes, req) {
      const recognizer = await create({ languages: [req.lang] });
      try {
        const drawing = recognizer.startDrawing({
          recognitionType: req.hint === "digits" ? "number" : "text",
          alternatives: req.alternatives ?? 3,
        });
        for (const s of strokes) {
          const bs = new StrokeCtor();
          for (const p of s.points) bs.addPoint({ x: p.x, y: p.y, t: s.start + p.t });
          drawing.addStroke(bs);
        }
        const out = await drawing.getPrediction();
        return {
          adapterId: BROWSER_ADAPTER_ID, adapterVersion: BROWSER_ADAPTER_VERSION, lang: req.lang, hint: req.hint,
          candidates: out.map((o) => ({ text: o.text })), status: "unconfirmed",
        };
      } finally {
        recognizer.finish();
      }
    },
  };
}
