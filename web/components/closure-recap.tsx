"use client";

// B8 item 34: the recap of a closure lesson, for pupils and families who missed it. The teacher
// writes it, or asks the copilot for a draft from their own notes on what was covered, edits it
// and saves it. Pupils see only what the teacher saved (design rule 6: AI drafts, the teacher
// decides). Names never go in: the notes are masked and the draft is checked for them.

import { useState } from "react";
import { Btn } from "@/components/ui/primitives";
import { ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { copilotApi } from "@/lib/ai";
import { draftReasonKey } from "@/components/copilot";
import { continuityApi, type RemoteSession } from "@/lib/continuity";

const RECAP_MAX = 1500;

export function RecapEditor({ session, classId, onSaved }: { session: RemoteSession; classId: string; onSaved: (s: RemoteSession) => void }) {
  const t = useT();
  const locale = useLocale();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState(session.recap ?? "");
  const [notes, setNotes] = useState("");
  const [draftId, setDraftId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");

  async function askDraft() {
    setBusy(true); setError(null); setStatus("");
    try {
      const d = await copilotApi.requestDraft(classId, "lesson_recap", {
        language: locale === "ar" ? "ar" : "en", subject: session.subject, standard_ids: [],
        notes: `${session.title}\n${notes}`,
      });
      if (d.status === "draft" && d.draft_text) { setText(d.draft_text); setDraftId(d.id); setStatus(t("b8.recap.drafted")); }
      else setError(t(draftReasonKey(d.reason)));
    } catch { setError(t("rasikh.loadFailed")); } finally { setBusy(false); }
  }

  async function save(clear = false) {
    setBusy(true); setError(null);
    try {
      const value = clear ? null : text.trim() || null;
      const s = await continuityApi.setRecap(session.id, value);
      if (value && draftId) await copilotApi.use(draftId, value).catch(() => undefined);
      setDraftId(null);
      if (clear) setText("");
      setStatus(t(clear ? "b8.recap.cleared" : "b8.recap.saved"));
      onSaved(s);
    } catch { setError(t("rasikh.loadFailed")); } finally { setBusy(false); }
  }

  if (!open) {
    return (
      <Btn tone="quiet" onClick={() => setOpen(true)}>
        {t(session.recap ? "b8.recap.edit" : "b8.recap.add")}
      </Btn>
    );
  }
  const notesId = `recap-notes-${session.id}`;
  const textId = `recap-text-${session.id}`;
  return (
    <div className="flex basis-full flex-col gap-2 rounded-md border border-border p-3">
      <p className="text-sm text-muted-foreground">{t("b8.recap.intro")}</p>
      <label htmlFor={notesId} className="text-sm font-semibold">{t("b8.recap.notes")}</label>
      <textarea id={notesId} value={notes} onChange={(e) => setNotes(e.target.value)} rows={2} maxLength={1500}
        className="rounded-sm border border-border bg-background p-2" placeholder={t("b8.recap.notesHint")} />
      <Btn tone="outline" disabled={busy} onClick={askDraft}>{t("b8.recap.draft")}</Btn>
      <label htmlFor={textId} className="text-sm font-semibold">{t("b8.recap.text")}</label>
      <textarea id={textId} value={text} onChange={(e) => setText(e.target.value)} rows={5} maxLength={RECAP_MAX}
        className="rounded-sm border border-border bg-background p-2" />
      <p className="text-xs text-muted-foreground">{t("b8.recap.count", { n: text.length, max: RECAP_MAX })}</p>
      <ErrorNote message={error} />
      <p role="status" className="text-sm">{status}</p>
      <div className="flex flex-wrap gap-2">
        <Btn disabled={busy || !text.trim()} onClick={() => save()}>{t("b8.recap.save")}</Btn>
        {session.recap && <Btn tone="quiet" disabled={busy} onClick={() => save(true)}>{t("b8.recap.clear")}</Btn>}
        <Btn tone="quiet" onClick={() => setOpen(false)}>{t("b8.recap.close")}</Btn>
      </div>
    </div>
  );
}
