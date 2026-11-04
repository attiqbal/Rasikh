"use client";

import { useEffect, useRef, useState } from "react";
import { Hand, X } from "lucide-react";
import { ApiError, newKey, post } from "@/lib/api";
import { Button } from "@/components/ui";

// "Ask examiner": the test-day "raise your hand". The examiner explains how the test works and
// takes reports of problems. Like a real proctor it never helps with the questions themselves,
// and nothing here is AI or touches the clock: the answers below are fixed text, and a message
// is stored for a person on the support team (POST /exams/{id}/help).

type Topic = "timing" | "calculator" | "tools" | "break" | "connection" | "device" | "unwell" | "other";

const FAQ: { topic: Topic | "questions"; q: string; a: (mock: boolean) => string }[] = [
  {
    topic: "timing",
    q: "How does the timer work?",
    a: () =>
      "Our server keeps the time, so the clock keeps running even if you close the page or lose connection. Reading and Writing modules are 32 minutes each, Math modules 35 minutes (longer with extended time). You can hide the timer, and it comes back for the last 5 minutes. When time runs out, your saved answers are handed in and the next part starts.",
  },
  {
    topic: "questions",
    q: "Can you help me with a question?",
    a: () =>
      "No. Just like on test day, the examiner can't explain, hint at or check any question. There is no penalty for a wrong answer, so if you are stuck, make your best guess, mark it for review and move on.",
  },
  {
    topic: "calculator",
    q: "Where is the calculator?",
    a: () =>
      "In Math, tap the calculator button at the top of the screen. You can use it on every Math question. The Formulas button above each Math question opens the formula list.",
  },
  {
    topic: "tools",
    q: "How do I mark, cross out or highlight?",
    a: () =>
      "Mark for review puts a bookmark on the question so you can find it in the question list. Tap the small button next to a choice to cross it out. Select some text and tap Highlight selection to highlight it. The Line reader helps you keep your place.",
  },
  {
    topic: "break",
    q: "When is the break?",
    a: (mock) =>
      mock
        ? "There is a 10-minute break between Reading and Writing and Math. In a mock it runs for the full 10 minutes, like the real SAT."
        : "There is a 10-minute break between Reading and Writing and Math. In practice mode you can end it early.",
  },
  {
    topic: "connection",
    q: "My internet dropped. Are my answers safe?",
    a: () =>
      "Yes. Answers are saved on this device and sent as soon as you are back online. The clock keeps running while you are offline. If a problem on our side cost you time, tell the examiner below; support can add minutes or let you start again.",
  },
  {
    topic: "unwell",
    q: "I don't feel well",
    a: () =>
      "Look after yourself first. The clock keeps running, so tell the examiner below and we will see what we can do. You can always take another mock later.",
  },
];

const TOPICS: { id: Topic; label: string }[] = [
  { id: "timing", label: "Timing" },
  { id: "calculator", label: "Calculator" },
  { id: "tools", label: "Tools" },
  { id: "break", label: "Break" },
  { id: "connection", label: "Connection" },
  { id: "device", label: "Screen or device" },
  { id: "unwell", label: "Feeling unwell" },
  { id: "other", label: "Something else" },
];

export function AskExaminer({ examId, mock, compact = false }: { examId: string; mock: boolean; compact?: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className={
          compact
            ? "flex min-h-11 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border border-border px-3 text-sm font-semibold"
            : "mx-auto flex min-h-11 items-center gap-2 rounded-full border border-border px-4 font-semibold"
        }
        aria-haspopup="dialog"
        aria-label="Ask examiner"
      >
        <Hand aria-hidden className="size-4" />
        {/* On a narrow phone the header also holds the timer, so the word "Ask" drops out. */}
        {compact ? <span><span className="hidden min-[420px]:inline">Ask e</span><span className="min-[420px]:hidden">E</span>xaminer</span> : "Ask examiner"}
      </button>
      {open && <Sheet examId={examId} mock={mock} onClose={() => setOpen(false)} />}
    </>
  );
}

function Sheet({ examId, mock, onClose }: { examId: string; mock: boolean; onClose: () => void }) {
  const [openFaq, setOpenFaq] = useState<number | null>(null);
  const [topic, setTopic] = useState<Topic>("other");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const key = useRef(newKey("help")); // one key per message, so a double tap sends it once
  const close = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    close.current?.focus();
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onClose]);

  async function send() {
    const text = msg.trim();
    if (!text || busy) return;
    setBusy(true);
    setNote(null);
    try {
      await post(`/exams/${examId}/help`, { topic, message: text }, key.current);
      setSent(true);
      setMsg("");
      key.current = newKey("help");
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : "Could not send. Your message is still here; try again when you are online.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-black/60 sm:items-center" onClick={onClose}>
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="examiner-title"
        onClick={(e) => e.stopPropagation()}
        className="pb-safe flex max-h-[88dvh] w-full max-w-lg flex-col gap-4 overflow-y-auto rounded-t-lg border border-border bg-card p-5 text-card-foreground sm:rounded-lg"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="examiner-title" className="font-display text-3xl uppercase leading-[0.9] tracking-[-0.03em] text-heading">
              Ask examiner
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Help with how the test works. The examiner can't help with the questions. The clock keeps running.
            </p>
          </div>
          <button ref={close} onClick={onClose} aria-label="Close and go back to the test" className="grid min-h-11 min-w-11 place-items-center">
            <X aria-hidden />
          </button>
        </div>

        <ul className="flex flex-col divide-y divide-border rounded-md border border-border">
          {FAQ.map((f, i) => (
            <li key={f.q}>
              <button
                onClick={() => setOpenFaq(openFaq === i ? null : i)}
                aria-expanded={openFaq === i}
                className="flex min-h-11 w-full items-center justify-between gap-2 px-3 py-2 text-left font-semibold"
              >
                {f.q}
                <span aria-hidden className="text-primary">{openFaq === i ? "–" : "+"}</span>
              </button>
              {openFaq === i && <p className="px-3 pb-3 text-sm">{f.a(mock)}</p>}
            </li>
          ))}
        </ul>

        <div className="flex flex-col gap-3">
          <h3 className="font-semibold text-heading">Tell the examiner about a problem</h3>
          {sent ? (
            <div role="status" className="flex flex-col gap-3 rounded-md border border-primary p-3">
              <p>
                Sent. A person on the Examutor support team reads every message. If a problem on our side
                cost you time, they can add minutes or let you start again.
              </p>
              <p className="text-sm text-muted-foreground">The clock is still running, so carry on with your test.</p>
              <div className="flex flex-wrap gap-2">
                <Button onClick={onClose}>Back to the test</Button>
                <Button variant="accent" onClick={() => setSent(false)}>Send another</Button>
              </div>
            </div>
          ) : (
            <>
              <div role="radiogroup" aria-label="What is it about?" className="flex flex-wrap gap-2">
                {TOPICS.map((t) => (
                  <button
                    key={t.id}
                    role="radio"
                    aria-checked={topic === t.id}
                    onClick={() => setTopic(t.id)}
                    className={`min-h-11 rounded-full border px-3 text-sm font-semibold ${
                      topic === t.id ? "border-primary bg-primary text-primary-foreground" : "border-border"
                    }`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
              <textarea
                aria-label="Your message to the examiner"
                value={msg}
                maxLength={500}
                rows={3}
                onChange={(e) => setMsg(e.target.value)}
                placeholder="For example: the calculator won't open."
                className="rounded-sm border border-border bg-background px-3 py-2 text-base text-heading placeholder:text-muted-foreground focus:border-primary"
              />
              {note && <p role="alert" className="text-sm text-danger">{note}</p>}
              <Button onClick={send} disabled={busy || !msg.trim()}>{busy ? "Sending…" : "Send to examiner"}</Button>
              <p className="text-xs text-muted-foreground">
                Please don't include answers or personal details. Questions about the test content won't be answered.
              </p>
            </>
          )}
        </div>
      </section>
    </div>
  );
}
