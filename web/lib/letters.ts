// Letter formation (KG to Grade 3): the letters a young pupil traces, and the guidance they get
// afterwards. The guidance is worked out on the device from the pupil's strokes and the letter's
// shape (drawn from the system font); nothing is marked, scored or sent. The server keeps only
// the pupil's latest try per letter, for their teacher to look at (lessons_pupil_ink).

export type Letter = {
  code: string; // "ar-01".."ar-28" or "en-a".."en-z", as the server accepts
  glyph: string;
  lang: "ar" | "en";
  /** Arabic letters: dots above or below the body, written after the body. */
  dots?: { n: 1 | 2 | 3; where: "above" | "below" };
};

const AR: [string, Letter["dots"]?][] = [
  ["ا"], ["ب", { n: 1, where: "below" }], ["ت", { n: 2, where: "above" }], ["ث", { n: 3, where: "above" }],
  ["ج", { n: 1, where: "below" }], ["ح"], ["خ", { n: 1, where: "above" }], ["د"],
  ["ذ", { n: 1, where: "above" }], ["ر"], ["ز", { n: 1, where: "above" }], ["س"],
  ["ش", { n: 3, where: "above" }], ["ص"], ["ض", { n: 1, where: "above" }], ["ط"],
  ["ظ", { n: 1, where: "above" }], ["ع"], ["غ", { n: 1, where: "above" }], ["ف", { n: 1, where: "above" }],
  ["ق", { n: 2, where: "above" }], ["ك"], ["ل"], ["م"],
  ["ن", { n: 1, where: "above" }], ["ه"], ["و"], ["ي", { n: 2, where: "below" }],
];

export const LETTERS: Letter[] = [
  ...AR.map(([glyph, dots], i) => ({ code: `ar-${String(i + 1).padStart(2, "0")}`, glyph, lang: "ar" as const, ...(dots ? { dots } : {}) })),
  ..."abcdefghijklmnopqrstuvwxyz".split("").map((c) => ({ code: `en-${c}`, glyph: c, lang: "en" as const })),
];

export const letterByCode = (code: string) => LETTERS.find((l) => l.code === code);

/** A letter's shape as a grid of cells (true = part of the letter), from a canvas drawing. */
export type Mask = { w: number; h: number; on: boolean[] };

export type Feedback = {
  /** Share of the pupil's ink that sits on (or right next to) the letter. */
  onLetter: number;
  /** Share of the letter that the pupil's ink went over. */
  covered: number;
  /** One message key for the child (b2.letters.say.*). */
  say: "start" | "stayOn" | "keepGoing" | "lovely";
};

/** Cells within `r` cells of the letter count as on it: a young child's line is wobbly. */
export function dilate(m: Mask, r: number): Mask {
  const out = new Array<boolean>(m.w * m.h).fill(false);
  for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) {
    if (!m.on[y * m.w + x]) continue;
    for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
      const nx = x + dx, ny = y + dy;
      if (nx >= 0 && ny >= 0 && nx < m.w && ny < m.h) out[ny * m.w + nx] = true;
    }
  }
  return { w: m.w, h: m.h, on: out };
}

/**
 * Guidance from the pupil's points (in mask cells). `tolerance` is how far off the letter a point
 * may be and still count as on it; `reach` is how much of a thick letter one line down its middle
 * covers. Thresholds are kind on purpose.
 */
export function feedback(mask: Mask, points: { x: number; y: number }[], tolerance = 2, reach = 4): Feedback {
  const cells = mask.on.filter(Boolean).length;
  if (points.length === 0 || cells === 0) return { onLetter: 0, covered: 0, say: "start" };
  const near = dilate(mask, tolerance);
  const inside = (x: number, y: number) => {
    const cx = Math.round(x), cy = Math.round(y);
    return cx >= 0 && cy >= 0 && cx < mask.w && cy < mask.h && near.on[cy * mask.w + cx];
  };
  const onLetter = points.filter((p) => inside(p.x, p.y)).length / points.length;
  const touched = new Array<boolean>(mask.w * mask.h).fill(false);
  for (const p of points) {
    const cx = Math.round(p.x), cy = Math.round(p.y);
    for (let dy = -reach; dy <= reach; dy++) for (let dx = -reach; dx <= reach; dx++) {
      const nx = cx + dx, ny = cy + dy;
      if (nx >= 0 && ny >= 0 && nx < mask.w && ny < mask.h) touched[ny * mask.w + nx] = true;
    }
  }
  let hit = 0;
  mask.on.forEach((v, i) => { if (v && touched[i]) hit++; });
  const covered = hit / cells;
  const say = onLetter < 0.6 ? "stayOn" : covered < 0.6 ? "keepGoing" : "lovely";
  return { onLetter, covered, say };
}

/** Points spaced along a stroke so a fast line counts as much as a slow one. */
export function resample(points: { x: number; y: number }[], step: number): { x: number; y: number }[] {
  if (points.length < 2) return points;
  const out = [points[0]];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    const n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / step));
    for (let k = 1; k <= n; k++) out.push({ x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n });
  }
  return out;
}
