"use client";

// A one-minute reading with a teacher (P5). The pupil sees only the words: no clock, no score, no
// comparison. The teacher taps what was misread; the server times the minute and counts.

import { useEffect, useRef, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { Select, Tick, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { fluencyApi, type Kind, type Listener, type Reading, type Started, type Week } from "@/lib/fluency";
import { pickRecordingType } from "@/lib/oral";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

export function ReadingResult({ r }: { r: Reading }) {
  const t = useT();
  const locale = useLocale();
  if (r.status !== "scored") return <p className="text-muted-foreground">{t("reading.stopped")}</p>;
  return (
    <div className="flex flex-col gap-2">
      <p>
        <strong className="text-heading">{t("reading.perMinute", { n: Math.round(r.per_minute ?? 0) })}</strong>
        {r.accuracy != null && <> · {t("reading.accuracy", { n: Math.round(r.accuracy * 100) })}</>}
        {r.band && <> · {t(`reading.band.${camel(r.band)}`)}</>}
      </p>
      {r.discontinued && <p className="text-sm">{t("reading.discontinued")}</p>}
      {r.comprehension && <p className="text-sm">{t("reading.understood", { right: r.comprehension.right, asked: r.comprehension.asked })}</p>}
      {(r.missed?.length ?? 0) > 0 && (
        <p className="text-sm">{t("reading.missed")} <bdi lang="ar" dir="rtl" className="text-lg text-heading">{r.missed!.join("، ")}</bdi></p>
      )}
      {r.next_step && <p className="rounded-md border border-border p-3"><span className="font-semibold text-heading">{t("reading.next")}</span> {r.next_step[locale === "ar" ? 1 : 0]}</p>}
    </div>
  );
}

/** Records only while the reading runs, and only when the teacher ticked it. */
function useRecorder() {
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  useEffect(() => () => { rec.current?.stream.getTracks().forEach((x) => x.stop()); }, []);
  return {
    async start(): Promise<boolean> {
      const type = typeof MediaRecorder === "undefined" ? null : pickRecordingType((m) => MediaRecorder.isTypeSupported(m));
      if (!type || !navigator.mediaDevices?.getUserMedia) return false;
      try {
        const r = new MediaRecorder(await navigator.mediaDevices.getUserMedia({ audio: true }), { mimeType: type, audioBitsPerSecond: 24000 });
        chunks.current = [];
        r.ondataavailable = (e) => { if (e.data.size) chunks.current.push(e.data); };
        rec.current = r;
        r.start();
        return true;
      } catch { return false; }
    },
    stop(): Promise<Blob | null> {
      const r = rec.current;
      if (!r || r.state === "inactive") return Promise.resolve(null);
      return new Promise((done) => {
        r.onstop = () => { r.stream.getTracks().forEach((x) => x.stop()); done(new Blob(chunks.current, { type: r.mimeType })); };
        r.stop();
      });
    },
  };
}

export function ReadingCheck({ classId, pupil, kinds, weeks, onDone }: {
  classId: string; pupil: Listener; kinds: Kind[]; weeks: Week[]; onDone: () => void;
}) {
  const t = useT();
  const locale = useLocale();
  const recorder = useRecorder();
  const [kind, setKind] = useState<Kind>(kinds[0]);
  const [week, setWeek] = useState<string>(weeks[0]?.id ?? "");
  const [record, setRecord] = useState(false);
  const [run, setRun] = useState<Started | null>(null);
  const [over, setOver] = useState(false);
  const [errors, setErrors] = useState<number[]>([]);
  const [last, setLast] = useState<number | null>(null);
  const [right, setRight] = useState<number[]>([]);
  const [result, setResult] = useState<Reading | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const audio = useRef<Promise<Blob | null> | null>(null);

  function end() { setOver(true); audio.current ??= recorder.stop(); }
  useEffect(() => {
    if (!run || over) return;
    // The server decides when the minute is over; the extra second keeps this screen behind it.
    const timer = window.setTimeout(end, run.probe.time_limit_s * 1000 + 1000);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run, over]);

  async function go(fn: () => Promise<void>) {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e.message : t("screens.saveFailed")); } finally { setBusy(false); }
  }
  const begin = () => go(async () => {
    const recording = record && await recorder.start();
    if (record && !recording) setNote(t("reading.noMic"));
    try { setRun(await fluencyApi.start(classId, pupil.pupil_id, kind, week || null)); }
    catch (e) { await recorder.stop(); throw e; }
  });
  const finished = () => go(async () => { await fluencyApi.finish(run!.reading_id); setLast(run!.probe.items.length - 1); end(); });
  const save = (stopped: boolean) => go(async () => {
    if (stopped) end();
    const attempted = last === null ? 0 : last + 1;
    setResult(await fluencyApi.save(run!.reading_id, stopped ? { attempted: 0, errors: [], questions_right: [], stopped } : {
      attempted, errors: errors.filter((i) => i < attempted), questions_right: right.filter((i) => run!.probe.questions[i].after_item <= attempted), stopped }));
    const blob = await audio.current;
    if (!stopped && blob && blob.size > 0 && !(await fluencyApi.record(run!.reading_id, blob))) setNote(t("reading.notKept"));
    onDone();
  });
  const flip = (list: number[], i: number) => (list.includes(i) ? list.filter((x) => x !== i) : [...list, i]);

  if (result) return (
    <Surface className="flex flex-col gap-4 p-6">
      <h2 className="text-xl font-semibold text-heading">{pupil.name}</h2>
      <ReadingResult r={result} />
      {result.placeholder && <p className="text-sm text-muted-foreground">{t("reading.placeholder")}</p>}
      {note && <p role="status" className="text-sm">{note}</p>}
      <Btn className="self-start" onClick={() => { setRun(null); setResult(null); setOver(false); setErrors([]); setLast(null); setRight([]); setNote(null); audio.current = null; }}>{t("reading.another")}</Btn>
    </Surface>
  );

  if (!run) return (
    <Surface className="flex flex-col gap-4 p-6">
      <h2 className="text-xl font-semibold text-heading">{t("reading.listenTo", { name: pupil.name })}</h2>
      <Select label={t("reading.what")} hint={t(`reading.hint.${camel(kind)}`)} value={kind} onChange={(e) => setKind(e.target.value as Kind)}>
        {kinds.map((k) => <option key={k} value={k}>{t(`reading.kind.${camel(k)}`)}</option>)}
      </Select>
      {weeks.length > 0 && (
        <Select label={t("reading.counts")} value={week} onChange={(e) => setWeek(e.target.value)}>
          {weeks.map((w) => <option key={w.id} value={w.id}>{t(w.level === "school" ? "reading.schoolWeek" : "reading.nationalWeek")}</option>)}
          <option value="">{t("reading.practice")}</option>
        </Select>
      )}
      {pupil.may_record && <Tick label={t("reading.record")} checked={record} onChange={setRecord} />}
      <p className="text-sm text-muted-foreground">{t("reading.how")}</p>
      <ErrorNote message={error} />
      <Btn className="self-start" disabled={busy} onClick={begin}>{t("reading.start")}</Btn>
    </Surface>
  );

  const { items, questions } = run.probe;
  const ask = over && last !== null ? questions.map((q, i) => ({ q, i })).filter(({ q }) => q.after_item <= last + 1) : [];
  return (
    <Surface className="flex flex-col gap-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <LiveStatus>{over ? t("reading.minuteOver") : t("reading.running")}</LiveStatus>
        <p className="font-semibold text-heading">{over ? t(last === null ? "reading.tapLast" : "reading.checkMarks") : t("reading.tapMissed")}</p>
        {!over && (
          <div className="flex gap-2">
            <Btn tone="outline" disabled={busy} onClick={finished}>{t("reading.finished")}</Btn>
            <Btn tone="quiet" disabled={busy} onClick={() => save(true)}>{t("reading.stop")}</Btn>
          </div>
        )}
      </div>
      <ol lang="ar" dir="rtl" className={`flex flex-wrap gap-2 ${run.probe.kind === "passage" ? "" : "justify-center"}`} aria-label={t(`reading.kind.${camel(run.probe.kind)}`)}>
        {items.map((w, i) => {
          const missed = errors.includes(i);
          const beyond = last !== null && i > last;
          return (
            <li key={i}>
              <button type="button" aria-pressed={missed} disabled={over && beyond && last !== null}
                aria-label={missed ? t("reading.markedMissed", { item: w }) : undefined}
                onClick={() => (over && last === null ? setLast(i) : setErrors((l) => flip(l, i)))}
                className={`min-h-14 min-w-14 rounded-md border px-3 text-3xl leading-relaxed ${missed ? "border-danger text-danger line-through" : "border-transparent text-heading"} ${i === last ? "outline outline-2 outline-primary" : ""} ${beyond ? "opacity-40" : ""}`}>
                {w}
              </button>
            </li>
          );
        })}
      </ol>
      {ask.length > 0 && (
        <fieldset className="flex flex-col gap-1">
          <legend className="mb-1 font-semibold text-heading">{t("reading.ask")}</legend>
          {ask.map(({ q, i }) => <Tick key={i} label={<span lang="ar" dir="rtl">{q.text_ar}{locale === "en" && <span lang="en" dir="ltr" className="ms-2 text-sm text-muted-foreground">{q.text_en}</span>}</span>} checked={right.includes(i)} onChange={() => setRight((l) => flip(l, i))} />)}
        </fieldset>
      )}
      <ErrorNote message={error} />
      {over && (
        <div className="flex flex-wrap gap-2">
          <Btn disabled={busy || last === null} onClick={() => save(false)}>{t("reading.save")}</Btn>
          {last !== null && <Btn tone="outline" onClick={() => setLast(null)}>{t("reading.changeLast")}</Btn>}
          {last === null && <Btn tone="outline" disabled={busy} onClick={() => save(false)}>{t("reading.readNone")}</Btn>}
          <Btn tone="quiet" disabled={busy} onClick={() => save(true)}>{t("reading.dontCount")}</Btn>
        </div>
      )}
      {note && <p role="status" className="text-sm">{note}</p>}
    </Surface>
  );
}

/** One pupil's readings, newest first: growth against their own earlier readings only. */
export function ReadingHistory({ classId, pupil }: { classId: string; pupil: string }) {
  const t = useT();
  const when = useWhen();
  const { data, error } = useLoad(() => fluencyApi.history(classId, pupil), [classId, pupil]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const rows = data.filter((r) => r.status !== "started").reverse();
  if (rows.length === 0) return <p className="text-muted-foreground">{t("reading.none")}</p>;
  return (
    <ul className="flex flex-col divide-y divide-border">
      {rows.map((r) => (
        <li key={r.reading_id} className="py-3">
          <p className="text-sm text-muted-foreground">{t(`reading.kind.${camel(r.kind)}`)} · {when(r.at)} · {t(r.tier === "practice" ? "reading.tierPractice" : "reading.tierCheck")}</p>
          <ReadingResult r={r} />
          <Listen reading={r.reading_id} />
        </li>
      ))}
    </ul>
  );
}

function Listen({ reading }: { reading: string }) {
  const t = useT();
  const [src, setSrc] = useState<string | null>(null);
  const [none, setNone] = useState(false);
  if (none) return <p className="text-sm text-muted-foreground">{t("reading.noRecording")}</p>;
  if (src) return <audio controls autoPlay src={src} className="mt-2 max-w-full" />;
  return <button type="button" className="min-h-11 text-sm underline" onClick={() => fluencyApi.play(reading).then(setSrc, () => setNone(true))}>{t("reading.listenBack")}</button>;
}

/** A parent's say on recordings. Shown only when the child's school records readings at all. */
export function RecordingConsent({ pupil }: { pupil: string }) {
  const t = useT();
  const [c, setC] = useState<{ asked: boolean; granted: boolean } | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { fluencyApi.consent(pupil).then(setC, () => setC(null)); }, [pupil]);
  if (!c || !(c.asked || c.granted)) return null;
  return (
    <Surface className="flex flex-col gap-2 p-6">
      <h2 className="font-semibold text-heading">{t("reading.parentTitle")}</h2>
      <p className="text-sm">{t("reading.parentIntro")}</p>
      <Tick label={t("reading.parentYes")} checked={c.granted} onChange={(v) => { setFailed(false); fluencyApi.setConsent(pupil, v).then(setC, () => setFailed(true)); }} />
      <ErrorNote message={failed ? t("screens.saveFailed") : null} />
    </Surface>
  );
}
