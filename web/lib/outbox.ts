// Offline answer saving. Every change is first written to this queue (localStorage), then sent.
// If the network drops, the queue is replayed in order when it returns. The server decides what
// is still accepted: anything stamped after the module's deadline is refused.

import { ApiError, put } from "./api";

export type Pending = {
  exam: string;
  position: number;
  body: {
    section: string;
    module_no: number;
    answer: string | null;
    revision: number;
    flagged: boolean;
    eliminated: string[];
    dwell_ms: number;
  };
};

const key = (exam: string) => `examutor.outbox.${exam}`;

export function readQueue(exam: string): Pending[] {
  try {
    return JSON.parse(window.localStorage.getItem(key(exam)) ?? "[]");
  } catch {
    return [];
  }
}
function writeQueue(exam: string, q: Pending[]) {
  if (q.length) window.localStorage.setItem(key(exam), JSON.stringify(q));
  else window.localStorage.removeItem(key(exam));
}

/** Add a change; later changes to the same question replace earlier ones that were never sent. */
export function enqueue(p: Pending) {
  const q = readQueue(p.exam).filter(
    (x) =>
      !(
        x.position === p.position &&
        x.body.section === p.body.section &&
        x.body.module_no === p.body.module_no
      ),
  );
  q.push(p);
  writeQueue(p.exam, q);
}

export type FlushResult = { sent: number; refused: number; offline: boolean };

let flushing = false;
export async function flush(exam: string): Promise<FlushResult> {
  const result: FlushResult = { sent: 0, refused: 0, offline: false };
  if (flushing) return result;
  flushing = true;
  try {
    for (;;) {
      const q = readQueue(exam);
      const next = q[0];
      if (!next) break;
      try {
        await put(`/exams/${exam}/items/${next.position}`, next.body);
        result.sent++;
      } catch (e) {
        if (e instanceof ApiError && e.status >= 400 && e.status < 500 && e.status !== 429) {
          result.refused++; // the server said no (module closed, bad entry): do not retry
        } else {
          result.offline = true;
          break;
        }
      }
      // Drop only what was sent: a newer change to the same question may have been queued meanwhile.
      writeQueue(
        exam,
        readQueue(exam).filter(
          (x) =>
            !(
              x.position === next.position &&
              x.body.section === next.body.section &&
              x.body.module_no === next.body.module_no &&
              x.body.revision === next.body.revision
            ),
        ),
      );
    }
  } finally {
    flushing = false;
  }
  return result;
}
