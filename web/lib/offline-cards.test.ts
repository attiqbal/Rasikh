// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  DECK_KEY, QUEUE_KEY, clearOffline, flushReviews, queueReview, readDeck, readQueue, saveDeck,
  type OfflineCard, type QueuedReview, type Store,
} from "./offline-cards.ts";

function memory(): Store & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return {
    data,
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => void data.set(k, v),
    removeItem: (k) => void data.delete(k),
  };
}

const card = (id: string): OfflineCard => ({
  id, box: 1,
  front: { id: `q-${id}`, stem: "2 + 2 = ?" } as unknown as OfflineCard["front"],
  back: { correct_answer: "4" } as unknown as OfflineCard["back"],
});
const now = new Date("2026-11-11T12:00:00Z");

test("a saved deck comes back for its student only", () => {
  const s = memory();
  saveDeck("stu-1", [card("a"), card("b")], now, s);
  assert.equal(readDeck("stu-1", now, s)?.cards.length, 2);
  assert.equal(readDeck("stu-2", now, s), null);
  assert.equal(readDeck(undefined, now, s)?.student, "stu-1");
});

test("a deck older than a week is not offered", () => {
  const s = memory();
  saveDeck("stu-1", [card("a")], now, s);
  assert.equal(readDeck("stu-1", new Date("2026-11-19T12:00:00Z"), s), null);
});

test("cards reviewed offline leave the deck; re-rating replaces, never duplicates", () => {
  const s = memory();
  saveDeck("stu-1", [card("a"), card("b")], now, s);
  queueReview("stu-1", "a", false, "k1", s);
  queueReview("stu-1", "a", true, "k2", s);
  assert.deepEqual(readDeck("stu-1", now, s)?.cards.map((c) => c.id), ["b"]);
  assert.deepEqual(readQueue(s).map((r) => [r.card, r.recalled, r.key]), [["a", true, "k2"]]);
});

test("flush sends in order, keeps the rest when the network drops again", async () => {
  const s = memory();
  queueReview("stu-1", "a", true, "k1", s);
  queueReview("stu-1", "b", false, "k2", s);
  queueReview("stu-1", "c", true, "k3", s);
  const seen: string[] = [];
  const res = await flushReviews(async (r: QueuedReview) => {
    seen.push(r.key);
    return r.card === "b" ? "offline" : "sent";
  }, s);
  assert.deepEqual(seen, ["k1", "k2"]);
  assert.deepEqual(res, { sent: 1, dropped: 0, left: 2 });
  assert.deepEqual(readQueue(s).map((r) => r.key), ["k2", "k3"]);
});

test("refused reviews are dropped; an empty queue is removed", async () => {
  const s = memory();
  queueReview("stu-1", "a", true, "k1", s);
  queueReview("stu-1", "b", true, "k2", s);
  const res = await flushReviews(async (r) => (r.card === "a" ? "drop" : "sent"), s);
  assert.deepEqual(res, { sent: 1, dropped: 1, left: 0 });
  assert.equal(s.data.has(QUEUE_KEY), false);
});

test("sign-out wipes the deck and the queue", () => {
  const s = memory();
  saveDeck("stu-1", [card("a")], now, s);
  queueReview("stu-1", "a", true, "k1", s);
  clearOffline(s);
  assert.equal(s.data.has(DECK_KEY), false);
  assert.equal(s.data.has(QUEUE_KEY), false);
});

test("broken storage never throws", () => {
  const s = memory();
  s.data.set(DECK_KEY, "{not json");
  s.data.set(QUEUE_KEY, "nope");
  assert.equal(readDeck("stu-1", now, s), null);
  assert.deepEqual(readQueue(s), []);
});
