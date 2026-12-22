"use client";

// B7 oral checks (item 33): what each pupil said, as the teacher confirms it. The teacher types
// it, or records the pupil on this device and asks the school's own speech engine for a draft,
// then edits and confirms. Audio stays in this tab's memory until it is sent for a draft; the
// server keeps no audio and no unconfirmed draft. A transcript never changes a judgement.

import { useCallback, useEffect, useRef, useState } from "react";
import { Btn } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { evidenceApi, type OralPupil, type OralStatus } from "@/lib/evidence";
import { clock, pickRecordingType, transcriptEdited } from "@/lib/oral";
import { camel } from "@/lib/rasikh";
import { toBase64 } from "@/lib/study";

type Lang = "ar" | "en";

export function OralTranscripts({ checkId, names }: { checkId: string; names: Map<string, string> }) {
  const t = useT();
  const [status, setStatus] = useState<OralStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try {
      setStatus(await evidenceApi.oral(checkId));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed"));
    }
  }, [checkId, t]);
  useEffect(() => { void load(); }, [load]);

  if (error) return <p role="alert" className="text-sm">{error}</p>;
  if (!status) return <p className="text-sm text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-3 rounded-md border border-border p-4">
      <p className="max-w-prose text-sm text-muted-foreground">{t("b7.oral.intro")}</p>
      {status.engine === "off" && <p className="text-sm">{t("b7.oral.noEngine")}</p>}
      <ul className="flex flex-col gap-4">
        {status.pupils.map((p) => (
          <PupilTranscript key={p.pupil_id} checkId={checkId} pupil={p} engine={status.engine}
            maxSeconds={status.max_seconds} name={names.get(p.pupil_id) ?? t("b7.oral.pupil")} onSaved={load} />
        ))}
      </ul>
    </div>
  );
}

function PupilTranscript({ checkId, pupil, engine, maxSeconds, name, onSaved }: {
  checkId: string; pupil: OralPupil; engine: string; maxSeconds: number; name: string; onSaved: () => void;
}) {
  const t = useT();
  const [lang, setLang] = useState<Lang>(pupil.transcript?.language ?? "ar");
  const [text, setText] = useState(pupil.transcript?.text ?? "");
  const [draft, setDraft] = useState<{ text: string; engine: string } | null>(null);
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const timer = useRef<number | null>(null);

  useEffect(() => () => {
    if (timer.current) window.clearInterval(timer.current);
    rec.current?.stream.getTracks().forEach((tr) => tr.stop());
  }, []);

  const refusal = (e: unknown) =>
    e instanceof ApiError && e.status === 422 && /^[a-z_]+$/.test(e.message)
      ? t(`b7.oral.refusal.${camel(e.message)}`) : e instanceof ApiError ? e.message : t("rasikh.loadFailed");

  async function send(blob: Blob) {
    setBusy(true);
    setNote(t("b7.oral.drafting"));
    try {
      const audio = toBase64(new Uint8Array(await blob.arrayBuffer()));
      const out = await evidenceApi.oralDraft(checkId, pupil.pupil_id, { audio_base64: audio, language: lang });
      setDraft({ text: out.draft, engine: out.engine });
      setText(out.draft);
      setNote(out.empty ? t("b7.oral.heardNothing") : t("b7.oral.draftReady"));
    } catch (e) {
      setNote(refusal(e));
    } finally {
      setBusy(false);
    }
  }

  async function start() {
    const type = typeof MediaRecorder === "undefined" ? null : pickRecordingType((m) => MediaRecorder.isTypeSupported(m));
    if (!type || !navigator.mediaDevices?.getUserMedia) {
      setNote(t("b7.oral.noRecorder"));
      return;
    }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setNote(t("b7.oral.noMicrophone"));
      return;
    }
    const chunks: Blob[] = [];
    const r = new MediaRecorder(stream, { mimeType: type, audioBitsPerSecond: 24000 });
    r.ondataavailable = (ev) => { if (ev.data.size) chunks.push(ev.data); };
    r.onstop = () => {
      stream.getTracks().forEach((tr) => tr.stop());
      if (timer.current) window.clearInterval(timer.current);
      setRecording(false);
      void send(new Blob(chunks, { type }));
    };
    rec.current = r;
    setSeconds(0);
    setRecording(true);
    setNote(t("b7.oral.recordingNow"));
    const began = Date.now();
    timer.current = window.setInterval(() => {
      const s = (Date.now() - began) / 1000;
      setSeconds(s);
      if (s >= maxSeconds && r.state === "recording") r.stop();
    }, 250);
    r.start();
  }

  async function confirm() {
    setBusy(true);
    try {
      const used = draft?.engine ?? "typed";
      await evidenceApi.confirmTranscript(checkId, pupil.pupil_id, {
        text, language: lang, engine: used, edited: draft ? transcriptEdited(draft.text, text) : false,
      });
      setDraft(null);
      setNote(t("b7.oral.saved"));
      onSaved();
    } catch (e) {
      setNote(refusal(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    try {
      await evidenceApi.removeTranscript(checkId, pupil.pupil_id);
      setText("");
      setDraft(null);
      setNote(t("b7.oral.removed"));
      onSaved();
    } catch (e) {
      setNote(refusal(e));
    } finally {
      setBusy(false);
    }
  }

  const fieldId = `oral-${checkId}-${pupil.pupil_id}`;
  return (
    <li className="flex flex-col gap-2">
      <label htmlFor={fieldId} className="text-sm font-medium text-heading">{t("b7.oral.whatTheySaid", { name })}</label>
      <textarea id={fieldId} dir="auto" rows={3} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)}
        className="rounded-md border border-border bg-background p-3 text-base text-heading" />
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm">
          {t("b7.oral.language")}
          <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} disabled={recording}
            className="min-h-11 rounded-sm border border-border bg-background px-3">
            <option value="ar">{t("b7.oral.arabic")}</option>
            <option value="en">{t("b7.oral.english")}</option>
          </select>
        </label>
        {engine !== "off" && (pupil.draft_available ? (
          recording
            ? <Btn type="button" onClick={() => rec.current?.stop()}>{t("b7.oral.stop", { time: clock(seconds) })}</Btn>
            : <Btn type="button" tone="outline" onClick={() => void start()} disabled={busy}>{t("b7.oral.record")}</Btn>
        ) : (
          <span className="text-sm text-muted-foreground">{t(`b7.oral.refusal.${camel(pupil.draft_reason ?? "not_available")}`)}</span>
        ))}
        <Btn type="button" onClick={() => void confirm()} disabled={busy || recording || !text.trim()}>{t("b7.oral.confirm")}</Btn>
        {pupil.transcript && <Btn type="button" tone="quiet" onClick={() => void remove()} disabled={busy || recording}>{t("b7.oral.remove")}</Btn>}
      </div>
      {draft && <p className="text-xs text-muted-foreground">{t("b7.oral.checkDraft")}</p>}
      {pupil.transcript && !draft && (
        <p className="text-xs text-muted-foreground">
          {t(pupil.transcript.engine === "typed" ? "b7.oral.keptTyped" : pupil.transcript.edited ? "b7.oral.keptEdited" : "b7.oral.keptDraft")}
        </p>
      )}
      <p role="status" aria-live="polite" className="text-sm">{note}</p>
    </li>
  );
}
