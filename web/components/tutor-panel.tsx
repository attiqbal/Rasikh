"use client";

import { useState } from "react";
import { ApiError, get, newKey, post } from "@/lib/api";
import { Button } from "./ui";

type Reply = { reply: string; source: string; outcome: string };

// "Ask tutor" on a practice question. Before answering it gives the written hints; after, it
// explains. The server decides who answers: the AI when it is set up and allowed for this
// student, otherwise the built-in tutor, which uses the question's own written explanation,
// steps and notes on each wrong choice. It is off only during a mock.
export function TutorPanel({
  setId,
  position,
  answered,
}: {
  setId: string;
  position: number;
  answered: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<{ q?: string; a: string; ai?: boolean }[]>([]);
  const [msg, setMsg] = useState("");
  const [level, setLevel] = useState(1);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  // Hints before answering come from the question's own written hint ladder: no AI, no consent.
  async function nextHint() {
    setBusy(true);
    setNote(null);
    try {
      const r = await get<{ text: string }>(`/practice-sets/${setId}/items/${position}/hint?level=${level}`);
      setTurns((t) => [...t, { a: r.text }]);
      setLevel((l) => l + 1);
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : "Could not get a hint. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function ask(message: string) {
    if (!answered) return nextHint();
    setBusy(true);
    setNote(null);
    try {
      const r = await post<Reply>(
        `/practice-sets/${setId}/items/${position}/tutor`,
        { mode: "explain", level: 1, message },
        newKey("tutor"),
      );
      setTurns((t) => [...t, { q: message || undefined, a: r.reply, ai: r.source === "ai" }]);
      setMsg("");
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : "The tutor could not answer. Try again.");
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button
        variant="ghost"
        onClick={() => {
          setOpen(true);
          if (!answered) void nextHint(); // the first hint shows straight away
          else void ask(""); // the first explanation shows straight away
        }}
      >
        {answered ? "Ask tutor" : "Stuck? Get a hint"}
      </Button>
    );
  }
  return (
    <section aria-label="Tutor" className="flex flex-col gap-3 rounded-md border border-border p-4">
      <h3 className="font-semibold">{answered ? "Tutor" : "Hints"}</h3>
      {turns.map((t, i) => (
        <div key={i} className="flex flex-col gap-1">
          {t.q && <p className="text-sm text-muted-foreground">You: {t.q}</p>}
          <p className="whitespace-pre-wrap">{t.a}</p>
        </div>
      ))}
      {note && <p role="alert" className="text-sm text-danger">{note}</p>}
      {answered && (
        <input
          aria-label="Ask a question about this problem"
          value={msg}
          maxLength={600}
          onChange={(e) => setMsg(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !busy) void ask(msg); }}
          placeholder='Ask anything, e.g. "why not B?" or "show the steps"'
          className="min-h-11 rounded-sm border border-border bg-background px-3 text-heading"
        />
      )}
      <Button onClick={() => ask(msg)} disabled={busy || (!answered && level > 3)}>
        {busy ? "Thinking…" : answered ? "Ask" : level > 3 ? "No more hints" : "Next hint"}
      </Button>
      <p className="text-xs text-muted-foreground">
        {!answered
          ? "Hints are written with the question. They point the way without giving the answer."
          : turns.some((t) => t.ai)
            ? "Some answers here come from an AI, which can be wrong. The written explanation above comes with the question."
            : "Answers come from the question's own written explanation and notes on each choice."}
      </p>
    </section>
  );
}
