"use client";

import { useState } from "react";
import { ApiError, newKey, post } from "@/lib/api";
import { Button } from "./ui";

type Reply = { reply: string; source: string; outcome: string };

// "Ask a question" inside a lesson. The server decides if the tutor is available (guardian AI
// consent, paid add-on, never during a mock) and answers only from the lesson notes so far.
export function LessonAsk({
  studentId,
  lessonId,
  block,
  available,
  reason,
}: {
  studentId: string;
  lessonId: string;
  block: number;
  available: boolean;
  reason: string | null;
}) {
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<{ q: string; a: string; stored: boolean }[]>([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  async function send() {
    const q = msg.trim();
    if (!q || busy) return;
    setBusy(true);
    setNote(null);
    try {
      const r = await post<Reply>(
        `/students/${studentId}/lessons/${lessonId}/ask`,
        { block, message: q },
        newKey("lesson-ask"),
      );
      setTurns((t) => [...t, { q, a: r.reply, stored: r.source !== "ai" }]);
      setMsg("");
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : "The tutor could not answer. Try again.");
    } finally {
      setBusy(false);
    }
  }

  if (!available) {
    return (
      <p className="text-sm text-muted-foreground">
        Questions to the AI tutor are off here. {reason ?? ""} A parent or guardian can turn it on
        from the student page.
      </p>
    );
  }
  if (!open) {
    return (
      <Button variant="ghost" onClick={() => setOpen(true)}>
        Ask a question about this
      </Button>
    );
  }
  return (
    <section aria-label="Ask the tutor" className="flex flex-col gap-3 rounded-md border border-border p-4">
      <h2 className="font-semibold">Ask about this lesson</h2>
      {turns.map((t, i) => (
        <div key={i} className="flex flex-col gap-1">
          <p className="text-sm text-muted-foreground">You: {t.q}</p>
          <p className="whitespace-pre-wrap">{t.a}</p>
          {t.stored && <p className="text-xs text-muted-foreground">Written answer, not from the AI.</p>}
        </div>
      ))}
      {note && <p role="alert" className="text-sm text-danger">{note}</p>}
      <input
        aria-label="Your question about this lesson"
        value={msg}
        maxLength={600}
        onChange={(e) => setMsg(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter") void send(); }}
        placeholder="What part is confusing?"
        className="min-h-11 rounded-sm border border-border bg-background px-3 text-heading"
      />
      <Button onClick={send} disabled={busy || !msg.trim()}>{busy ? "Thinking…" : "Ask"}</Button>
      <p className="text-xs text-muted-foreground">
        The tutor is an AI and can be wrong. It answers from the lesson so far, and the lesson text
        above is what counts.
      </p>
    </section>
  );
}
