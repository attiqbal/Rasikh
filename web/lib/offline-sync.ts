// Sends flashcard reviews made offline (lib/offline-cards.ts) once the device is back online.
// Kept apart from offline-cards.ts so that file stays free of network code and easy to test.

import { ApiError, newKey, post } from "./api";
import { clearOffline, flushReviews, queueReview, type FlushSummary, type OfflineCard, type QueuedReview, type SendResult } from "./offline-cards";

async function send(r: QueuedReview): Promise<SendResult> {
  try {
    await post(`/flashcards/${r.card}/review`, { recalled: r.recalled }, r.key);
    return "sent";
  } catch (e) {
    if (!(e instanceof ApiError)) return "offline"; // no network: keep it for later
    // Signed out, or the server is briefly unwell: keep it. Anything else (the card is gone,
    // the key was reused) will never succeed, so drop it.
    return e.status === 401 || e.status === 403 || e.status >= 500 ? "offline" : "drop";
  }
}

export const syncReviews = (): Promise<FlushSummary> => flushReviews(send);

/**
 * Rate a card: straight to the server when possible, otherwise into the offline queue.
 * Returns "queued" when it was saved on this device to send later.
 */
export async function rateCard(student: string, card: OfflineCard, recalled: boolean): Promise<"sent" | "queued"> {
  const key = newKey("card");
  if (typeof navigator !== "undefined" && navigator.onLine) {
    try {
      await post(`/flashcards/${card.id}/review`, { recalled }, key);
      return "sent";
    } catch (e) {
      if (e instanceof ApiError) throw e;
    }
  }
  queueReview(student, card.id, recalled, key);
  return "queued";
}

/** Sign-out: forget offline cards and ask the service worker to drop its cached files too. */
export function forgetDevice() {
  clearOffline();
  try {
    navigator.serviceWorker?.controller?.postMessage({ type: "clear" });
  } catch {
    // No service worker: nothing cached.
  }
}
