// Offline flashcards for the installed app (docs/product/PWA.md).
//
// When the flashcards page loads online, the cards due now are kept on this device, so the
// student can keep reviewing on a train or with no signal. Reviews made offline wait in a queue
// and are sent, in order, when the connection is back. Each queued review carries its own
// Idempotency-Key, so a resend after a dropped answer cannot count twice. The server still
// decides every schedule (the Leitner boxes); this is a study aid and never touches a score.
//
// Only the current student's due cards are kept (question, answer and explanation: the same
// thing the page already shows), and sign-out wipes them with clearOffline().

import type { Feedback, Question } from "./api";

export type OfflineCard = { id: string; box: number; front: Question; back: Feedback };
export type Deck = { student: string; saved_at: string; cards: OfflineCard[] };
export type QueuedReview = { key: string; student: string; card: string; recalled: boolean };

/** The bit of localStorage this module needs, so tests can pass a plain object. */
export type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

export const DECK_KEY = "examutor.offline.deck";
export const QUEUE_KEY = "examutor.offline.reviews";
/** A deck older than this is not offered offline: due dates will have moved on. */
export const MAX_AGE_MS = 7 * 24 * 60 * 60 * 1000;

function store(s?: Store): Store | null {
  if (s) return s;
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

function readJson<T>(s: Store | null, key: string, fallback: T): T {
  try {
    const raw = s?.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function writeJson(s: Store | null, key: string, value: unknown) {
  try {
    s?.setItem(key, JSON.stringify(value));
  } catch {
    // Storage full or blocked (private browsing): offline study is simply not available.
  }
}

/** Keep the cards due now for this student (replaces any earlier deck). */
export function saveDeck(student: string, cards: OfflineCard[], now = new Date(), s?: Store) {
  writeJson(store(s), DECK_KEY, { student, saved_at: now.toISOString(), cards } satisfies Deck);
}

export function readQueue(s?: Store): QueuedReview[] {
  return readJson<QueuedReview[]>(store(s), QUEUE_KEY, []);
}

/**
 * The saved deck, minus cards already reviewed offline. With `student` it only returns that
 * student's deck. Null when there is none, or it is too old to be useful.
 */
export function readDeck(student?: string, now = new Date(), s?: Store): Deck | null {
  const st = store(s);
  const deck = readJson<Deck | null>(st, DECK_KEY, null);
  if (!deck || !Array.isArray(deck.cards)) return null;
  if (student && deck.student !== student) return null;
  if (now.getTime() - new Date(deck.saved_at).getTime() > MAX_AGE_MS) return null;
  const done = new Set(readQueue(st ?? undefined).filter((r) => r.student === deck.student).map((r) => r.card));
  return { ...deck, cards: deck.cards.filter((c) => !done.has(c.id)) };
}

/** Queue one review made offline. A second rating of the same card replaces the first. */
export function queueReview(student: string, card: string, recalled: boolean, key: string, s?: Store) {
  const st = store(s);
  const q = readQueue(st ?? undefined).filter((r) => !(r.student === student && r.card === card));
  q.push({ key, student, card, recalled });
  writeJson(st, QUEUE_KEY, q);
}

export type SendResult = "sent" | "drop" | "offline";
export type FlushSummary = { sent: number; dropped: number; left: number };

/**
 * Send queued reviews in order. `send` returns "sent", "drop" (the server refused it for good,
 * such as a card that no longer exists) or "offline" (stop and try again later).
 */
export async function flushReviews(send: (r: QueuedReview) => Promise<SendResult>, s?: Store): Promise<FlushSummary> {
  const st = store(s);
  const out: FlushSummary = { sent: 0, dropped: 0, left: 0 };
  for (const r of readQueue(st ?? undefined)) {
    const res = await send(r);
    if (res === "offline") break;
    if (res === "sent") out.sent++;
    else out.dropped++;
    // Remove just this one (by key), so a review queued meanwhile is kept.
    writeJson(st, QUEUE_KEY, readQueue(st ?? undefined).filter((x) => x.key !== r.key));
  }
  out.left = readQueue(st ?? undefined).length;
  if (!out.left) st?.removeItem(QUEUE_KEY);
  return out;
}

/** Forget every offline copy (sign-out, or another account signs in on this device). */
export function clearOffline(s?: Store) {
  const st = store(s);
  st?.removeItem(DECK_KEY);
  st?.removeItem(QUEUE_KEY);
}
