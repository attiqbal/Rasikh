"use client";

import { examOfId } from "@/lib/courses";
import { useState } from "react";
import { ApiError, get, newKey, post, type PracticeSet } from "@/lib/api";
import { Button } from "./ui";
import { useT } from "./i18n-provider";

type Suggestion = { label: string; message: string; step: number };
type Link = { kind: "trap" | "lesson" | "practice"; label: string; href?: string; skill_id?: string; student_id?: string };
type Reply = { reply: string; source: string; outcome: string; suggestions?: Suggestion[]; links?: Link[] };
type Turn = { q?: string; a: string; ai?: boolean };

// "Ask tutor" on a practice question. Before answering it gives hints: the question's own
// written ladder, or the skill's when the question has none. After answering it coaches: why the
// chosen option is wrong and the trap it set, then taps for a step-by-step walkthrough, any
// choice, the trap, a simpler retelling and a speed tip, plus links to the trap page, the lesson
// and three more questions like it. The server decides who answers: the AI when it is set up
// and allowed for this student, otherwise the built-in tutor. It is off during a mock.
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
  const t = useT();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [chips, setChips] = useState<Suggestion[]>([]);
  const [links, setLinks] = useState<Link[]>([]);
  const [msg, setMsg] = useState("");
  const [level, setLevel] = useState(1);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  // Hints before answering come from written hint ladders: no AI, no consent.
  async function nextHint() {
    setBusy(true);
    setNote(null);
    try {
      const r = await get<{ text: string; links?: Link[] }>(`/practice-sets/${setId}/items/${position}/hint?level=${level}`);
      setTurns((prev) => [...prev, { q: t("tutor.hintOf", { n: level }), a: r.text }]);
      setLinks(r.links ?? []);
      setLevel((l) => l + 1);
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : t("tutor.hintFailed"));
    } finally {
      setBusy(false);
    }
  }

  async function ask(message: string, step = 0, shown?: string) {
    if (!answered) return nextHint();
    setBusy(true);
    setNote(null);
    try {
      const r = await post<Reply>(
        `/practice-sets/${setId}/items/${position}/tutor`,
        { mode: "explain", level: 1, message, step },
        newKey("tutor"),
      );
      setTurns((t) => [...t, { q: shown ?? (message || undefined), a: r.reply, ai: r.source === "ai" }]);
      setChips(r.suggestions ?? []);
      setLinks(r.links ?? []);
      setMsg("");
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : t("tutor.answerFailed"));
    } finally {
      setBusy(false);
    }
  }

  async function practiseMore(link: Link) {
    if (!link.student_id || !link.skill_id) return;
    setBusy(true);
    try {
      const set = await post<PracticeSet>(`/students/${link.student_id}/practice-sets`, { skill_id: link.skill_id, count: 3, exam: examOfId(link.skill_id) }, newKey("tutor-more"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : t("tutor.practiceFailed"));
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
          else void ask(""); // the coach's opener shows straight away
        }}
      >
        {answered ? t("tutor.ask") : t("tutor.getHint")}
      </Button>
    );
  }
  return (
    <section aria-label={t("tutor.tutor")} className="flex flex-col gap-3 rounded-md border border-border p-4">
      <h3 className="font-semibold">{answered ? t("tutor.tutor") : t("tutor.hints")}</h3>
      <div className="flex flex-col gap-3" aria-live="polite">
        {turns.map((t, i) => (
          <div key={i} className="flex flex-col gap-1">
            {t.q && <p className="self-end rounded-md bg-muted px-3 py-1 text-sm text-muted-foreground">{t.q}</p>}
            <div className="tutor-reply flex flex-col gap-2">
              {t.a.split("\n").map((line, j) => (
                <p key={j} className={/^\d+\. /.test(line) ? "ps-4" : undefined}>{line}</p>
              ))}
            </div>
          </div>
        ))}
      </div>
      {note && <p role="alert" className="text-sm text-danger">{note}</p>}
      {answered && chips.length > 0 && (
        <div role="group" aria-label={t("tutor.askNext")} className="flex flex-wrap gap-2">
          {chips.map((c) => (
            <button
              key={`${c.label}-${c.step}`}
              type="button"
              disabled={busy}
              onClick={() => void ask(c.message, c.step, c.label)}
              className="min-h-11 rounded-full border border-border px-4 text-sm font-semibold hover:border-primary disabled:opacity-50"
            >
              {c.label}
            </button>
          ))}
        </div>
      )}
      {links.length > 0 && (
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {links.map((l) =>
            l.kind === "practice" ? (
              <button key={l.kind} type="button" disabled={busy} onClick={() => void practiseMore(l)} className="min-h-11 text-sm font-semibold underline">
                {l.label}
              </button>
            ) : (
              <a key={l.kind} href={l.href} className="flex min-h-11 items-center text-sm font-semibold underline">
                {l.label}
              </a>
            ),
          )}
        </div>
      )}
      {answered && (
        <input
          aria-label={t("tutor.askAbout")}
          value={msg}
          maxLength={600}
          onChange={(e) => setMsg(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !busy && msg.trim()) void ask(msg);
          }}
          placeholder='Ask anything, e.g. "why not B?" or "walk me through it"'
          className="min-h-11 rounded-sm border border-border bg-background px-3 text-heading"
        />
      )}
      <Button onClick={() => (answered ? ask(msg) : nextHint())} disabled={busy || (!answered && level > 3) || (answered && !msg.trim())}>
        {busy ? t("tutor.thinking") : answered ? t("tutor.askButton") : level > 3 ? t("tutor.noMore") : t("tutor.nextHint")}
      </Button>
      <p className="text-xs text-muted-foreground">
        {!answered
          ? t("tutor.hintsNote")
          : turns.some((t) => t.ai)
            ? t("tutor.aiNote")
            : t("tutor.builtInNote")}
      </p>
    </section>
  );
}
