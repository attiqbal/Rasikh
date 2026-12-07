"use client";

import { useEffect, useRef, useState } from "react";
import { Hand, X } from "lucide-react";
import { ApiError, newKey, post, type ExamRules } from "@/lib/api";
import { Button } from "@/components/ui";

// "Ask examiner": the test-day "raise your hand". The examiner explains how the test works and
// takes reports of problems. Like a real proctor it never helps with the questions themselves,
// and nothing here is AI or touches the clock: the answers below are fixed text, and a message
// is stored for a person on the support team (POST /exams/{id}/help).

type Topic = "timing" | "calculator" | "tools" | "break" | "connection" | "device" | "unwell" | "other";

// The answers come from the server (backend mock_rules.py), one set per exam, so a GRE or GMAT
// mock never shows SAT minutes or SAT tools.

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

export function AskExaminer({ examId, mock, rules, compact = false }: { examId: string; mock: boolean; rules?: ExamRules; compact?: boolean }) {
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
      {open && <Sheet examId={examId} mock={mock} faq={rules?.faq ?? []} onClose={() => setOpen(false)} />}
    </>
  );
}

function Sheet({ examId, faq, onClose }: { examId: string; mock: boolean; faq: { topic: string; q: string; a: string }[]; onClose: () => void }) {
  const [openFaq, setOpenFaq] = useState<number | null>(null);
  const [topic, setTopic] = useState<Topic>("other");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [removed, setRemoved] = useState(false);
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
      const r = await post<{ redacted?: boolean }>(`/exams/${examId}/help`, { topic, message: text }, key.current);
      setRemoved(r.redacted === true);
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
              Help with how the test works. The examiner can't help with the questions. The clock keeps running, and we cannot change it during your test.
            </p>
          </div>
          <button ref={close} onClick={onClose} aria-label="Close and go back to the test" className="grid min-h-11 min-w-11 place-items-center">
            <X aria-hidden />
          </button>
        </div>

        <ul className="flex flex-col divide-y divide-border rounded-md border border-border">
          {faq.map((f, i) => (
            <li key={f.q}>
              <button
                onClick={() => setOpenFaq(openFaq === i ? null : i)}
                aria-expanded={openFaq === i}
                className="flex min-h-11 w-full items-center justify-between gap-2 px-3 py-2 text-start font-semibold"
              >
                {f.q}
                <span aria-hidden className="text-primary">{openFaq === i ? "–" : "+"}</span>
              </button>
              {openFaq === i && <p className="px-3 pb-3 text-sm">{f.a}</p>}
            </li>
          ))}
        </ul>

        <div className="flex flex-col gap-3">
          <h3 className="font-semibold text-heading">Tell the examiner about a problem</h3>
          {sent ? (
            <div role="status" className="flex flex-col gap-3 rounded-md border border-primary p-3">
              <p>
                Sent. A person on the Examutor support team reads every message after your test. We cannot
                change your clock while you are taking it, so carry on and keep going.
              </p>
              {removed && (
                <p className="text-sm text-muted-foreground">We took out an email address, phone number or markup from your message.</p>
              )}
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
                Please don't include answers, email addresses, phone numbers or other personal details: we remove them. Questions about the test content won't be answered.
              </p>
            </>
          )}
        </div>
      </section>
    </div>
  );
}
