"use client";

import { useState } from "react";
import { ApiError, newKey, post } from "@/lib/api";
import { Button } from "./ui";

type Reply = { reply: string; source: string; outcome: string };

// "Ask tutor" inside a lesson. Answers come only from the lesson notes so far: from the AI when it
// is set up and allowed for this student, otherwise the built-in tutor quotes the matching notes.
// The server decides; it is off only without guardian consent or during a mock.
export function LessonAsk({
  studentId,
  lessonId,
  block,
  available,
  reason,
  ai,
  startOpen = false,
}: {
  studentId: string;
  lessonId: string;
  block: number;
  available: boolean;
  reason: string | null;
  ai: boolean;
  startOpen?: boolean;
}) {
  const [open, setOpen] = useState(startOpen);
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
      setTurns((t) => [...t, { q, a: r.reply, stored: r.source === "stored" }]);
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
        {reason ?? "The tutor is not available right now."}
      </p>
    );
  }
  if (!open) {
    return (
      <Button variant="ghost" onClick={() => setOpen(true)}>
        Ask tutor
      </Button>
    );
  }
  return (
    <section aria-label="Ask the tutor" className={startOpen ? "flex flex-col gap-3" : "flex flex-col gap-3 rounded-md border border-border p-4"}>
      {!startOpen && <h2 className="font-semibold">Ask about this lesson</h2>}
      {turns.map((t, i) => (
        <div key={i} className="flex flex-col gap-1">
          <p className="text-sm text-muted-foreground">You: {t.q}</p>
          <p className="whitespace-pre-wrap">{t.a}</p>
          {t.stored && <p className="text-xs text-muted-foreground">The AI could not answer, so this comes from the lesson text.</p>}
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
        {ai
          ? "The tutor is an AI and can be wrong. It answers from the lesson so far, and the lesson text above is what counts."
          : "The tutor answers by finding the parts of this lesson that match your question."}
      </p>
    </section>
  );
}
