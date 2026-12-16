// "Next-word machine" (Rasikh B11 AI lab): a tiny language model a class builds from its own
// Arabic or English sentences, in the browser. It shows the probability of each possible next
// word, so pupils see that a language model predicts likely words, not true ones. No AI service
// is called and nothing leaves the device.

const DIACRITICS = /[ً-ٰٟـ]/g; // Arabic tashkeel and tatweel
const START = "<s>";

/** Split text into lower-case words. Arabic diacritics are removed by default so that the same
 * word with or without tashkeel counts once; punctuation in either script ends a word. */
export function tokenize(text: string, keepDiacritics = false): string[] {
  const t = keepDiacritics ? text : text.replace(DIACRITICS, "");
  return t
    .toLowerCase()
    .split(/[\s.,!?;:()"'«»،؛؟\-–—]+/u)
    .filter((w) => w.length > 0);
}

export type Model = { counts: Map<string, Map<string, number>>; sentences: number };

/** Count which word follows which (a bigram model). Each line is one sentence. */
export function train(text: string, keepDiacritics = false): Model {
  const counts = new Map<string, Map<string, number>>();
  let sentences = 0;
  for (const line of text.split(/\n|[.!?؟]/u)) {
    const words = tokenize(line, keepDiacritics);
    if (words.length === 0) continue;
    sentences += 1;
    let prev = START;
    for (const w of words) {
      const row = counts.get(prev) ?? new Map<string, number>();
      row.set(w, (row.get(w) ?? 0) + 1);
      counts.set(prev, row);
      prev = w;
    }
  }
  return { counts, sentences };
}

export type Next = { word: string; probability: number; count: number };

/** The possible next words after `previous` (or at the start of a sentence when it is null),
 * most likely first; ties in alphabetical order so the table never jumps about. */
export function nextWords(model: Model, previous: string | null): Next[] {
  const key = previous === null ? START : tokenize(previous).at(-1) ?? START;
  const row = model.counts.get(key);
  if (!row) return [];
  const total = [...row.values()].reduce((a, b) => a + b, 0);
  return [...row.entries()]
    .map(([word, count]) => ({ word, count, probability: count / total }))
    .sort((a, b) => b.count - a.count || a.word.localeCompare(b.word));
}

/** A small seeded random number generator, so a generated sentence can be replayed. */
export function seeded(seed: number): () => number {
  let s = seed >>> 0 || 1;
  return () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return (s >>> 0) / 4294967296;
  };
}

/** Generate up to `maxWords` words by sampling each next word by its probability. */
export function generate(model: Model, maxWords = 12, random: () => number = Math.random, start: string | null = null): string[] {
  const out: string[] = start ? tokenize(start) : [];
  let prev: string | null = out.at(-1) ?? null;
  while (out.length < maxWords) {
    const options = nextWords(model, prev);
    if (options.length === 0) break;
    let r = random();
    let pick = options[options.length - 1].word;
    for (const o of options) {
      if (r < o.probability) {
        pick = o.word;
        break;
      }
      r -= o.probability;
    }
    out.push(pick);
    prev = pick;
  }
  return out;
}
