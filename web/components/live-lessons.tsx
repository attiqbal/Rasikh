"use client";

// Live lessons for a class. `LiveJoin` is the pupil's or parent's short list with a join button;
// `LiveTeacher` plans, moves, starts and cancels them and settles attendance: the server proposes a
// list from who joined, and the teacher's word is final.

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select, Tick, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { meetingsApi, newLessonKey, type AttendanceLine, type Connection, type LiveLesson, type Provider } from "@/lib/meetings";
import { qatarParts, qatarTime } from "@/lib/qatar-time";

const DAY = 86_400_000;
const MINUTES = [20, 30, 40, 45, 60, 90];

function useRun() {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const run = useCallback(async (action: () => Promise<unknown>) => {
    setError(null);
    setBusy(true);
    try { await action(); return true; }
    catch (e) { setError(e instanceof ApiError && e.status !== 404 ? e.message : t("live.failed")); return false; }
    finally { setBusy(false); }
  }, [t]);
  return { error, busy, run };
}

export function LiveJoin({ classId, pupil }: { classId: string; pupil?: string }) {
  const t = useT();
  const when = useWhen();
  const { error, busy, run } = useRun();
  const [rows, setRows] = useState<LiveLesson[]>([]);
  useEffect(() => {
    meetingsApi.list(classId, new Date(), new Date(Date.now() + 7 * DAY), pupil).then(setRows, () => setRows([]));
  }, [classId, pupil]);
  if (rows.length === 0) return null;
  return (
    <Card>
      <h3 className="mb-2 font-semibold text-heading">{t("live.title")}</h3>
      <ErrorNote message={error} />
      <ul className="flex flex-col gap-2">
        {rows.map((m) => {
          const open = Date.now() >= new Date(m.starts_at).getTime() - 15 * 60_000;
          return (
            <li key={m.id} className="flex flex-wrap items-center justify-between gap-3">
              <span><span className="font-semibold text-heading">{m.title}</span> <span className="text-sm text-muted-foreground">{when(m.starts_at, true)}</span></span>
              {open ? <Btn disabled={busy} onClick={() => run(async () => { window.open((await meetingsApi.join(m.id, pupil)).url, "_blank", "noopener"); })}>{t("live.join")}</Btn>
                : <span className="text-sm text-muted-foreground">{t("live.opensLater")}</span>}
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

export function LiveTeacher({ classId, orgId, className, names }: { classId: string; orgId: string; className: string; names: Map<string, string> }) {
  const t = useT();
  const [rows, setRows] = useState<LiveLesson[] | null>(null);
  const [connections, setConnections] = useState<Connection[]>([]);
  const [failed, setFailed] = useState(false);
  const load = useCallback(async () => {
    try { setRows(await meetingsApi.list(classId, new Date(Date.now() - 14 * DAY), new Date(Date.now() + 60 * DAY))); }
    catch { setFailed(true); }
  }, [classId]);
  useEffect(() => { void load(); meetingsApi.connections(orgId).then(setConnections, () => setConnections([])); }, [load, orgId]);
  if (failed) return <ErrorNote message={t("rasikh.notFound")} />;
  if (!rows) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const now = Date.now();
  const coming = rows.filter((m) => m.status === "scheduled" && new Date(m.ends_at).getTime() > now);
  const past = rows.filter((m) => m.status === "scheduled" && new Date(m.ends_at).getTime() <= now).reverse();
  return (
    <>
      <PlanLesson classId={classId} orgId={orgId} className={className} connections={connections} onDone={load} />
      <section aria-labelledby="live-coming" className="flex flex-col gap-3">
        <h2 id="live-coming" className="text-2xl font-semibold text-heading">{t("live.coming")}</h2>
        {coming.length === 0 ? <p className="text-muted-foreground">{t("live.noneComing")}</p> : coming.map((m) => <Coming key={`${m.id}-${m.starts_at}`} m={m} onDone={load} />)}
      </section>
      {past.length > 0 && (
        <section aria-labelledby="live-past" className="flex flex-col gap-3">
          <h2 id="live-past" className="text-2xl font-semibold text-heading">{t("live.past")}</h2>
          {past.map((m) => <Past key={m.id} m={m} names={names} />)}
        </section>
      )}
    </>
  );
}

function TimeFields({ date, time, minutes, set }: { date: string; time: string; minutes: number; set: (v: { date?: string; time?: string; minutes?: number }) => void }) {
  const t = useT();
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <Field label={t("live.date")} type="date" required value={date} onChange={(e) => set({ date: e.target.value })} />
      <Field label={t("live.time")} type="time" required value={time} onChange={(e) => set({ time: e.target.value })} />
      <Select label={t("live.length")} value={minutes} onChange={(e) => set({ minutes: Number(e.target.value) })}>
        {[...new Set([...MINUTES, minutes])].sort((a, b) => a - b).map((n) => <option key={n} value={n}>{t("common.minutes", { n })}</option>)}
      </Select>
    </div>
  );
}

function PlanLesson({ classId, orgId, className, connections, onDone }: { classId: string; orgId: string; className: string; connections: Connection[]; onDone: () => Promise<void> }) {
  const t = useT();
  const { error, busy, run } = useRun();
  const [v, setV] = useState({ date: "", time: "09:00", minutes: 40 });
  const [title, setTitle] = useState(className);
  const [provider, setProvider] = useState<Provider>("manual");
  const [link, setLink] = useState("");
  const [key, setKey] = useState(newLessonKey);
  const [done, setDone] = useState(false);
  const choices = connections.filter((c) => c.provider === "manual" || c.connected).map((c) => c.provider);
  useEffect(() => { if (choices.length && !choices.includes(provider)) setProvider(choices[0]); }, [choices, provider]);
  async function save(e: FormEvent) {
    e.preventDefault();
    setDone(false);
    const start = qatarTime(v.date, v.time);
    const ok = await run(() => meetingsApi.schedule(classId, {
      provider, title: title.trim(), starts_at: start.toISOString(), ends_at: new Date(start.getTime() + v.minutes * 60_000).toISOString(),
      link: provider === "manual" ? link.trim() : null,
    }, key));
    if (!ok) return;
    setKey(newLessonKey());
    setLink("");
    setDone(true);
    await onDone();
  }
  return (
    <Surface className="p-5">
      <form onSubmit={save} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-heading">{t("live.plan")}</h2>
        <Field label={t("live.name")} required maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} />
        <p className="-mt-2 text-sm text-muted-foreground">{t("live.noNames")}</p>
        <TimeFields {...v} set={(x) => setV((cur) => ({ ...cur, ...x }))} />
        <Select label={t("live.where")} value={provider} onChange={(e) => setProvider(e.target.value as Provider)}>
          {choices.map((p) => <option key={p} value={p}>{t(`live.provider.${p}`)}</option>)}
        </Select>
        {provider === "manual" && <Field label={t("live.link")} type="url" required maxLength={500} dir="ltr" placeholder="https://" value={link} onChange={(e) => setLink(e.target.value)} />}
        {provider === "manual" && <p className="-mt-2 text-sm text-muted-foreground">{t("live.linkHint")}</p>}
        <ErrorNote message={error} />
        {done && <p role="status">{t("live.planned")}</p>}
        <span className="flex flex-wrap items-center gap-4">
          <Btn type="submit" disabled={busy || choices.length === 0}>{t("live.planButton")}</Btn>
          <Link href={`/app/school/live/${orgId}`} className="inline-flex min-h-11 items-center underline">{t("live.connections.link")}</Link>
        </span>
      </form>
    </Surface>
  );
}

function Coming({ m, onDone }: { m: LiveLesson; onDone: () => Promise<void> }) {
  const t = useT();
  const when = useWhen();
  const { error, busy, run } = useRun();
  const [moving, setMoving] = useState(false);
  const [sure, setSure] = useState(false);
  const [v, setV] = useState(() => ({ ...qatarParts(m.starts_at), minutes: Math.round((new Date(m.ends_at).getTime() - new Date(m.starts_at).getTime()) / 60_000) }));
  async function move(e: FormEvent) {
    e.preventDefault();
    const start = qatarTime(v.date, v.time);
    if (await run(() => meetingsApi.move(m.id, { starts_at: start.toISOString(), ends_at: new Date(start.getTime() + v.minutes * 60_000).toISOString(), link: null }))) await onDone();
  }
  return (
    <Card>
      <p className="font-semibold text-heading">{m.title}</p>
      <p className="text-sm text-muted-foreground">{when(m.starts_at, true)} · {t(`live.provider.${m.provider}`)}{m.record_to_cloud ? ` · ${t("live.recorded")}` : ""}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Btn disabled={busy} onClick={() => run(async () => { window.open((await meetingsApi.host(m.id)).url, "_blank", "noopener"); })}>{t("live.start")}</Btn>
        <Btn tone="outline" aria-expanded={moving} onClick={() => setMoving(!moving)}>{t("live.move")}</Btn>
        {!sure ? <Btn tone="quiet" onClick={() => setSure(true)}>{t("live.cancel")}</Btn> : (
          <Btn tone="danger" disabled={busy} onClick={async () => { if (await run(() => meetingsApi.cancel(m.id))) await onDone(); }}>{t("live.cancelSure")}</Btn>
        )}
      </div>
      {moving && (
        <form onSubmit={move} className="mt-3 flex flex-col gap-3">
          <TimeFields {...v} set={(x) => setV((cur) => ({ ...cur, ...x }))} />
          <Btn type="submit" disabled={busy} className="self-start">{t("live.moveSave")}</Btn>
        </form>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}

function Past({ m, names }: { m: LiveLesson; names: Map<string, string> }) {
  const t = useT();
  const when = useWhen();
  const { error, busy, run } = useRun();
  const [lines, setLines] = useState<AttendanceLine[] | null>(null);
  const [present, setPresent] = useState<Record<string, boolean>>({});
  const [files, setFiles] = useState<{ kind: string; available_until: string | null }[] | null>(null);
  const show = (rows: AttendanceLine[]) => {
    setLines(rows);
    setPresent(Object.fromEntries(rows.filter((r) => r.pupil_id).map((r) => [r.pupil_id as string, r.present])));
  };
  async function open() {
    await run(async () => {
      const have = await meetingsApi.attendance(m.id);
      show(have.length > 0 ? have : await meetingsApi.propose(m.id));
    });
  }
  const confirmed = lines !== null && lines.length > 0 && lines.every((l) => l.status === "confirmed");
  const pupils = (lines ?? []).filter((l) => l.pupil_id).sort((a, b) => (names.get(a.pupil_id as string) ?? "").localeCompare(names.get(b.pupil_id as string) ?? ""));
  const strangers = (lines ?? []).filter((l) => !l.pupil_id);
  return (
    <Card>
      <p className="font-semibold text-heading">{m.title}</p>
      <p className="text-sm text-muted-foreground">{when(m.starts_at, true)}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {!lines && <Btn tone="outline" disabled={busy} onClick={open}>{t("live.attendance.open")}</Btn>}
        {m.record_to_cloud && !files && <Btn tone="quiet" disabled={busy} onClick={() => run(async () => setFiles(await meetingsApi.recordings(m.id)))}>{t("live.recordings.open")}</Btn>}
      </div>
      <ErrorNote message={error} />
      {files && (files.length === 0 ? <p className="text-sm text-muted-foreground">{t("live.recordings.none")}</p> : (
        <ul className="mt-2 text-sm">
          {files.map((f, i) => <li key={i}>{t(f.kind === "transcript" ? "live.recordings.transcript" : "live.recordings.recording")}{f.available_until ? ` · ${t("live.recordings.until", { date: when(f.available_until) })}` : ""}</li>)}
          <li className="text-muted-foreground">{t("live.recordings.where")}</li>
        </ul>
      ))}
      {lines && (
        <div className="mt-3 flex flex-col gap-2">
          <p className="text-sm text-muted-foreground">{t(confirmed ? "live.attendance.confirmed" : "live.attendance.check")}</p>
          <ul>
            {pupils.map((l) => {
              const id = l.pupil_id as string;
              return (
                <li key={id}><Tick disabled={confirmed} checked={present[id] ?? false} onChange={(x) => setPresent((p) => ({ ...p, [id]: x }))}
                  label={<>{names.get(id) ?? t("b3.unknownPupil")}{l.minutes !== null && <span className="text-sm text-muted-foreground"> · {t("common.minutes", { n: l.minutes })}</span>}</>} /></li>
              );
            })}
          </ul>
          {strangers.length > 0 && <p className="text-sm">{t("live.attendance.unmatched", { names: strangers.map((l) => l.unmatched_label).join(t("common.listJoin")) })}</p>}
          {!confirmed && <Btn className="self-start" disabled={busy} onClick={() => run(async () => show(await meetingsApi.confirm(m.id, present)))}>{t("live.attendance.confirm")}</Btn>}
        </div>
      )}
    </Card>
  );
}
