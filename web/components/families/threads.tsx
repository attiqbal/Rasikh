"use client";
// Logged messages between a parent and a member of staff (B5): the list, one conversation, and
// starting a new one. Nobody can edit or delete a message; both sides can report one.

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Mic, Square } from "lucide-react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, TextArea, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ApiError, newKey } from "@/lib/api";
import { threadsApi, type Message, type OpenThread, type Thread } from "@/lib/family";
import { pickRecordingType } from "@/lib/oral";

export function ThreadList({ threads, leader }: { threads: Thread[]; leader?: boolean }) {
  const t = useT();
  const when = useWhen();
  if (threads.length === 0) return <p className="text-muted-foreground">{t("b5.threads.none")}</p>;
  return (
    <ul className="flex flex-col gap-2">
      {threads.map((th) => (
        <li key={th.id}>
          <Link href={`/app/messages/${th.id}`} className="flex min-h-11 flex-wrap items-center justify-between gap-2 rounded-lg bg-card p-4 hover:bg-surface-3">
            <span className="min-w-0">
              <span dir="auto" className={`block [overflow-wrap:anywhere] ${th.unread ? "font-semibold text-heading" : ""}`}>{th.topic}</span>
              <span className="block text-sm text-muted-foreground [overflow-wrap:anywhere]">
                {[th.pupil_name, leader ? `${th.parent_label ?? t("b5.threads.parent")}, ${th.staff_label ?? ""}` : th.mine_as === "parent" ? th.staff_label : th.parent_label ?? t("b5.threads.parent")].filter(Boolean).join(" · ")}
              </span>
            </span>
            <span className="flex gap-2 text-sm">
              {!!th.unread && <span className="rounded-full bg-primary px-2 text-primary-foreground">{t("b5.threads.unread", { n: th.unread })}</span>}
              {th.status === "closed" && <span className="rounded-full border border-border px-2">{t("b5.threads.closed")}</span>}
              <span className="text-muted-foreground">{when(th.created_at)}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function NewThread({ pupil, people, onStarted }: { pupil: string; people: { id: string; label: string }[]; onStarted: (th: OpenThread) => void }) {
  const t = useT();
  const [other, setOther] = useState(people[0]?.id ?? "");
  const [topic, setTopic] = useState("");
  const [body, setBody] = useState("");
  const [key] = useState(() => newKey("thread"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (people.length === 0) return <p className="text-muted-foreground">{t("b5.threads.nobody")}</p>;
  return (
    <form className="flex flex-col gap-3" onSubmit={async (e) => {
      e.preventDefault(); setBusy(true); setError(null);
      try { onStarted(await threadsApi.start({ pupil_id: pupil, other_id: other, topic, body }, key)); }
      catch (err) { setError(err instanceof ApiError ? err.message : t("screens.saveFailed")); setBusy(false); }
    }}>
      <Select label={t("b5.threads.to")} value={other} onChange={(e) => setOther(e.target.value)}>
        {people.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
      </Select>
      <Field label={t("b5.threads.topic")} dir="auto" maxLength={120} required value={topic} onChange={(e) => setTopic(e.target.value)} />
      <TextArea label={t("b5.threads.message")} maxLength={2000} required value={body} onChange={(e) => setBody(e.target.value)} />
      <p className="text-sm text-muted-foreground">{t("b5.threads.kept")}</p>
      <ErrorNote message={error} />
      <Button type="submit" className="w-fit" disabled={busy || !topic.trim() || !body.trim()}>{t("b5.threads.send")}</Button>
    </form>
  );
}

export function Conversation({ thread, act }: { thread: OpenThread; act: (a: () => Promise<unknown>) => Promise<boolean> }) {
  const t = useT();
  const staff = thread.viewer === "staff";
  return (
    <div className="flex flex-col gap-4">
      <p className="text-sm text-muted-foreground [overflow-wrap:anywhere]">
        {t("b5.threads.between", { child: thread.pupil_name ?? "", staff: thread.staff_label ?? "", parent: thread.parent_label ?? t("b5.threads.theirParent") })}
      </p>
      {thread.viewer === "leader" && <p className="rounded-sm border border-border px-3 py-2 text-sm">{t("b5.threads.leaderNote")}</p>}
      {thread.viewer === "parent" && <p className="text-sm text-muted-foreground">{t("b5.threads.replyTime", { n: thread.reply_within_school_days })}</p>}
      <ol className="flex flex-col gap-3">
        {thread.messages.map((m) => <li key={m.id}><Bubble m={m} canTranslate={staff && !m.mine} act={act} /></li>)}
      </ol>
      {thread.status === "closed" ? <p>{t("b5.threads.closedNote")}</p> : thread.viewer !== "leader" && <Reply id={thread.id} staff={staff} act={act} />}
      {thread.status === "open" && thread.viewer !== "parent" && (
        <Btn tone="quiet" className="w-fit" onClick={() => act(() => threadsApi.close(thread.id))}>{t("b5.threads.close")}</Btn>
      )}
    </div>
  );
}

function Bubble({ m, canTranslate, act }: { m: Message; canTranslate: boolean; act: (a: () => Promise<unknown>) => Promise<boolean> }) {
  const t = useT();
  const when = useWhen();
  const [audio, setAudio] = useState<string | null>(null);
  const [reported, setReported] = useState(false);
  return (
    <div className={`max-w-prose rounded-lg p-4 ${m.mine ? "ms-auto border border-border" : "bg-card"}`}>
      <p className="mb-1 text-sm text-muted-foreground">{[t(m.mine ? "b5.threads.you" : `b5.threads.${m.from}`), when(m.sent_at, true)].join(" · ")}</p>
      {m.body && <p dir="auto" className="whitespace-pre-line [overflow-wrap:anywhere]">{m.body}</p>}
      {m.voice_note && (audio ? <audio controls src={audio} className="mt-2 w-full max-w-sm" /> : (
        <Btn tone="outline" className="mt-2" onClick={() => act(async () => setAudio((await threadsApi.voiceUrl(m.id)).url))}>{t("b5.threads.listen")}</Btn>
      ))}
      {m.translation && (
        <div className="mt-3 border-t border-border pt-3">
          <p className="text-sm text-muted-foreground">{t(m.translation_kind === "sender_reviewed" ? "b5.threads.translationChecked" : "b5.threads.translationAuto")}</p>
          <p dir="auto" lang={m.translation_language ?? undefined} className="whitespace-pre-line">{m.translation}</p>
        </div>
      )}
      <p className="mt-2 flex flex-wrap items-center gap-x-4 text-sm text-muted-foreground">
        {m.mine && !m.delivered && <span>{t("b5.threads.held", { when: when(m.deliver_at, true) })}</span>}
        {m.mine && m.delivered && <span>{t(m.read ? "b5.threads.read" : "b5.threads.delivered")}</span>}
        {canTranslate && !m.translation && m.body && <button type="button" className="min-h-11 underline" onClick={() => act(() => threadsApi.translate(m.id))}>{t("b5.threads.translate")}</button>}
        {!m.mine && (reported ? <span role="status">{t("b5.threads.reported")}</span> : (
          <button type="button" className="min-h-11 underline" onClick={async () => setReported(await act(() => threadsApi.report(m.id)))}>{t("b5.threads.report")}</button>
        ))}
      </p>
    </div>
  );
}

function Reply({ id, staff, act }: { id: string; staff: boolean; act: (a: () => Promise<unknown>) => Promise<boolean> }) {
  const t = useT();
  const [body, setBody] = useState("");
  const [translation, setTranslation] = useState<string | null>(null);
  const [voice, setVoice] = useState<Blob | null>(null);
  const [key, setKey] = useState(() => newKey("msg"));
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  async function send() {
    setBusy(true);
    const ok = await act(async () => {
      const file = voice ? (await threadsApi.uploadVoice(id, voice)).voice_file_id : null;
      await threadsApi.send(id, { body, translation: translation?.trim() || null, voice_file_id: file }, key);
    });
    if (ok) { setBody(""); setTranslation(null); setVoice(null); setKey(newKey("msg")); }
    setBusy(false);
  }
  async function draft() {
    setNote(null); setBusy(true);
    try { setTranslation((await threadsApi.draftTranslation(id, body)).text); }
    catch { setTranslation(""); setNote(t("b5.threads.noAi")); }
    setBusy(false);
  }
  return (
    <Card>
      <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); void send(); }}>
        <TextArea label={t("b5.threads.reply")} maxLength={2000} value={body} onChange={(e) => setBody(e.target.value)} />
        {staff && translation === null && body.trim() && <Btn tone="outline" className="w-fit" disabled={busy} onClick={draft}>{t("b5.threads.addTranslation")}</Btn>}
        {note && <p role="status" className="text-sm">{note}</p>}
        {translation !== null && <TextArea label={t("b5.threads.translation")} hint={t("b5.threads.translationHint")} maxLength={2000} value={translation} onChange={(e) => setTranslation(e.target.value)} />}
        <Recorder voice={voice} setVoice={setVoice} />
        <p className="text-sm text-muted-foreground">{t("b5.threads.kept")}</p>
        <Button type="submit" className="w-fit" disabled={busy || (!body.trim() && !voice)}>{t("b5.threads.send")}</Button>
      </form>
    </Card>
  );
}

const MAX_SECONDS = 300;

export function Recorder({ voice, setVoice }: { voice: Blob | null; setVoice: (b: Blob | null) => void }) {
  const t = useT();
  const rec = useRef<MediaRecorder | null>(null);
  const timer = useRef<number | null>(null);
  const [on, setOn] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => () => { if (timer.current) window.clearTimeout(timer.current); rec.current?.stream.getTracks().forEach((x) => x.stop()); }, []);
  useEffect(() => {
    if (!voice) { setUrl(null); return; }
    const u = URL.createObjectURL(voice);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [voice]);

  async function start() {
    setNote(null);
    const type = typeof MediaRecorder === "undefined" ? null : pickRecordingType((m) => MediaRecorder.isTypeSupported(m));
    if (!type || !navigator.mediaDevices?.getUserMedia) { setNote(t("b5.threads.noRecorder")); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: Blob[] = [];
      const r = new MediaRecorder(stream, { mimeType: type, audioBitsPerSecond: 24000 });
      r.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
      r.onstop = () => { stream.getTracks().forEach((x) => x.stop()); if (timer.current) window.clearTimeout(timer.current); setOn(false); setVoice(new Blob(chunks, { type })); };
      rec.current = r;
      r.start();
      timer.current = window.setTimeout(() => r.state === "recording" && r.stop(), MAX_SECONDS * 1000);
      setOn(true);
    } catch { setNote(t("b5.threads.noRecorder")); }
  }
  return (
    <div className="flex flex-wrap items-center gap-3">
      {on ? <Btn tone="danger" onClick={() => rec.current?.stop()}><Square aria-hidden className="size-4" />{t("b5.threads.stop")}</Btn>
        : !voice && <Btn tone="outline" onClick={start}><Mic aria-hidden className="size-4" />{t("b5.threads.record")}</Btn>}
      {voice && url && <><audio controls src={url} className="max-w-full" /><Btn tone="quiet" onClick={() => setVoice(null)}>{t("b5.threads.discard")}</Btn></>}
      {note && <p role="status" className="text-sm">{note}</p>}
    </div>
  );
}
