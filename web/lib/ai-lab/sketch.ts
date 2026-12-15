// "Teach the machine" (Rasikh B11 AI lab): a glass-box classifier for pupils' drawings.
// Everything runs on the pupil's device. Nothing is sent to a server or an AI service, and
// nothing is stored unless the pupil saves their work elsewhere. The model is k-nearest
// neighbours on a small grid, chosen because a pupil can see *why* it guessed: the answer comes
// with the pupil's own drawings it was closest to. Works with a pencil, a finger or a mouse.

export type Point = { x: number; y: number };
export type Stroke = Point[];

export const GRID = 16;

/** Draw strokes onto a GRID x GRID grid of 0..1 values, scaled and centred to fit, so the same
 * shape drawn small or large, here or there, gives a similar grid. Empty input gives zeros. */
export function rasterize(strokes: Stroke[], size = GRID): number[] {
  const grid = new Array<number>(size * size).fill(0);
  const pts = strokes.flat();
  if (pts.length === 0) return grid;
  const minX = Math.min(...pts.map((p) => p.x));
  const maxX = Math.max(...pts.map((p) => p.x));
  const minY = Math.min(...pts.map((p) => p.y));
  const maxY = Math.max(...pts.map((p) => p.y));
  const span = Math.max(maxX - minX, maxY - minY) || 1;
  const pad = 1;
  const scale = (size - 1 - 2 * pad) / span;
  const offX = (size - 1 - (maxX - minX) * scale) / 2;
  const offY = (size - 1 - (maxY - minY) * scale) / 2;
  const map = (p: Point): Point => ({ x: (p.x - minX) * scale + offX, y: (p.y - minY) * scale + offY });
  const plot = (x: number, y: number) => {
    const cx = Math.round(x);
    const cy = Math.round(y);
    for (let dy = -1; dy <= 1; dy++) {
      for (let dx = -1; dx <= 1; dx++) {
        const gx = cx + dx;
        const gy = cy + dy;
        if (gx < 0 || gy < 0 || gx >= size || gy >= size) continue;
        const v = dx === 0 && dy === 0 ? 1 : 0.35;
        const i = gy * size + gx;
        grid[i] = Math.max(grid[i], v);
      }
    }
  };
  for (const stroke of strokes) {
    const s = stroke.map(map);
    if (s.length === 1) plot(s[0].x, s[0].y);
    for (let i = 1; i < s.length; i++) {
      const steps = Math.max(1, Math.ceil(Math.hypot(s[i].x - s[i - 1].x, s[i].y - s[i - 1].y) * 2));
      for (let t = 0; t <= steps; t++) {
        plot(s[i - 1].x + ((s[i].x - s[i - 1].x) * t) / steps, s[i - 1].y + ((s[i].y - s[i - 1].y) * t) / steps);
      }
    }
  }
  return grid;
}

export type Example = { label: string; vector: number[] };
export type Neighbour = { label: string; index: number; distance: number };
export type Prediction = { label: string | null; confidence: number; neighbours: Neighbour[] };

function distance(a: number[], b: number[]): number {
  let d = 0;
  for (let i = 0; i < a.length; i++) d += (a[i] - b[i]) ** 2;
  return Math.sqrt(d);
}

/** Guess the label of `vector` from the k closest examples. Confidence is the share of the
 * neighbours' votes the winning label got (a pupil can count it), not a calibrated probability.
 * Ties go to the label with the closest example. */
export function predict(examples: Example[], vector: number[], k = 3): Prediction {
  if (examples.length === 0) return { label: null, confidence: 0, neighbours: [] };
  const ranked = examples
    .map((e, index) => ({ label: e.label, index, distance: distance(e.vector, vector) }))
    .sort((a, b) => a.distance - b.distance || a.index - b.index);
  const neighbours = ranked.slice(0, Math.min(k, ranked.length));
  const votes = new Map<string, number>();
  for (const n of neighbours) votes.set(n.label, (votes.get(n.label) ?? 0) + 1);
  let best: string | null = null;
  let bestVotes = -1;
  for (const n of neighbours) {
    const v = votes.get(n.label)!;
    if (v > bestVotes) {
      best = n.label;
      bestVotes = v;
    }
  }
  return { label: best, confidence: bestVotes / neighbours.length, neighbours };
}

/** Split examples into training and test sets: every `every`-th example of each label is kept
 * for testing, so the split is the same each time and every label is tested. */
export function split(examples: Example[], every = 4): { train: Example[]; test: Example[] } {
  const seen = new Map<string, number>();
  const train: Example[] = [];
  const test: Example[] = [];
  for (const e of examples) {
    const n = (seen.get(e.label) ?? 0) + 1;
    seen.set(e.label, n);
    (n % every === 0 ? test : train).push(e);
  }
  return { train, test };
}

export type Evaluation = {
  labels: string[];
  /** matrix[actual][predicted] counts, in `labels` order. */
  matrix: number[][];
  correct: number;
  total: number;
  /** Correct out of ten, rounded, for younger pupils. */
  outOfTen: number;
};

export function evaluate(train: Example[], test: Example[], k = 3): Evaluation {
  const labels = [...new Set([...train, ...test].map((e) => e.label))].sort();
  const matrix = labels.map(() => labels.map(() => 0));
  let correct = 0;
  for (const e of test) {
    const p = predict(train, e.vector, k).label;
    const a = labels.indexOf(e.label);
    const q = p === null ? -1 : labels.indexOf(p);
    if (q >= 0) matrix[a][q] += 1;
    if (p === e.label) correct += 1;
  }
  const total = test.length;
  return { labels, matrix, correct, total, outOfTen: total ? Math.round((correct / total) * 10) : 0 };
}

/** The most common mistake in an evaluation, for "what does your model mix up?". */
export function commonestMistake(e: Evaluation): { actual: string; predicted: string; count: number } | null {
  let best: { actual: string; predicted: string; count: number } | null = null;
  e.matrix.forEach((row, a) => row.forEach((count, p) => {
    if (a !== p && count > 0 && (!best || count > best.count)) best = { actual: e.labels[a], predicted: e.labels[p], count };
  }));
  return best;
}

/** Strokes from a Rasikh ink document (B12's format), skipping erased strokes. */
export function strokesFromInk(doc: { strokes: { id: string; points: Point[] }[]; erased: string[] }): Stroke[] {
  const gone = new Set(doc.erased);
  return doc.strokes.filter((s) => !gone.has(s.id)).map((s) => s.points.map((p) => ({ x: p.x, y: p.y })));
}
