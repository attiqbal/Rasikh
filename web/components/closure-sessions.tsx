"use client";

// The teacher's tools for a closure day (Rasikh 2031, B8): add a lesson when the school has no
// timetable in Rasikh, give a live lesson its link, make it self-paced, add a recorded explanation,
// and plan the return to school: what was taught, who was rarely reached and what families needed.

import { useEffect, useState, type FormEvent } from "react";
import { ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { useFormSubject, useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { continuityApi, span, type RemoteSession, type ReturnSummary } from "@/lib/continuity";
import { qatarTime } from "@/lib/qatar-time";

const SUBJECTS = ["arabic", "islamic", "qatar_history", "english", "maths", "science", "computing", "ai"] as const;

function useSave() {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  async function save(action: () => Promise<unknown>) {
    setError(null);
    try { await action(); return true; }
    catch (e) { setError(e instanceof ApiError && e.status !== 404 ? e.message : t("rasikh.saveFailed")); return false; }
  }
  return { error, save };
}

export function SessionTools({ session, onSaved }: { session: RemoteSession; onSaved: () => void }) {
  const t = useT();
  const { error, save } = useSave();
  const [open, setOpen] = useState(false);
  const [link, setLink] = useState("");
  const [video, setVideo] = useState(session.explanation_url ?? "");
  async function run(action: () => Promise<unknown>) { if (await save(action)) { setOpen(false); onSaved(); } }
  if (!open) return <button type="button" className="min-h-11 underline" onClick={() => setOpen(true)}>{t(session.needs_link ? "b8.tools.addLink" : "b8.tools.open")}</button>;
  return (
    <div className="flex basis-full flex-col gap-3 rounded-[var(--radius-lg)] border border-hairline p-4">
      {session.mode === "live" && (
        <form className="flex flex-wrap items-end gap-3" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(() => continuityApi.setLink(session.id, "manual", link.trim())); }}>
          <div className="min-w-60 flex-1"><Field label={t("b8.tools.link")} type="url" required dir="ltr" placeholder="https://" maxLength={500} value={link} onChange={(e) => setLink(e.target.value)} /></div>
          <Btn type="submit">{t("b8.tools.saveLink")}</Btn>
        </form>
      )}
      <form className="flex flex-wrap items-end gap-3" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(() => continuityApi.setExplanation(session.id, video.trim() || null)); }}>
        <div className="min-w-60 flex-1"><Field label={t("b8.tools.video")} type="url" dir="ltr" placeholder="https://" maxLength={500} value={video} onChange={(e) => setVideo(e.target.value)} /></div>
        <Btn type="submit" tone="outline">{t("b8.tools.saveVideo")}</Btn>
      </form>
      <div className="flex flex-wrap gap-2">
        <Btn tone="outline" onClick={() => run(() => continuityApi.setMode(session.id, session.mode === "live" ? "self_paced" : "live"))}>{t(session.mode === "live" ? "b8.tools.makeSelfPaced" : "b8.tools.makeLive")}</Btn>
        <Btn tone="quiet" onClick={() => setOpen(false)}>{t("b7.results.cancel")}</Btn>
      </div>
      <ErrorNote message={error} />
    </div>
  );
}

export function AddSession({ classId, onSaved }: { classId: string; onSaved: () => void }) {
  const t = useT();
  const subjectName = useSubjectName();
  const { error, save } = useSave();
  const [subject, setSubject] = useFormSubject();
  const [v, setV] = useState({ day: span(0)[0], time: "09:00", minutes: 30, title: "", mode: "live" as RemoteSession["mode"] });
  const set = (x: Partial<typeof v>) => setV((c) => ({ ...c, ...x }));
  async function add(e: FormEvent) {
    e.preventDefault();
    const start = qatarTime(v.day, v.time);
    if (await save(() => continuityApi.addSession(classId, {
      day: v.day, starts_at: start.toISOString(), ends_at: new Date(start.getTime() + v.minutes * 60_000).toISOString(), subject, title: v.title.trim(), mode: v.mode,
    }))) { set({ title: "" }); onSaved(); }
  }
  return (
    <Surface className="p-5">
      <form onSubmit={add} className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold text-heading">{t("b8.tools.add")}</h2>
        <Field label={t("live.name")} required maxLength={120} value={v.title} onChange={(e) => set({ title: e.target.value })} />
        <div className="grid gap-3 sm:grid-cols-2">
          <Select label={t("b7.subject")} value={subject} onChange={(e) => setSubject(e.target.value)}>{SUBJECTS.map((s) => <option key={s} value={s}>{subjectName(s)}</option>)}</Select>
          <Select label={t("b8.tools.mode")} value={v.mode} onChange={(e) => set({ mode: e.target.value as RemoteSession["mode"] })}>
            <option value="live">{t("b8.mode.live")}</option><option value="self_paced">{t("b8.mode.selfPaced")}</option>
          </Select>
          <Field label={t("live.date")} type="date" required value={v.day} onChange={(e) => set({ day: e.target.value })} />
          <Field label={t("live.time")} type="time" required value={v.time} onChange={(e) => set({ time: e.target.value })} />
          <Select label={t("live.length")} value={v.minutes} onChange={(e) => set({ minutes: Number(e.target.value) })}>{[15, 20, 30, 40, 45, 60].map((n) => <option key={n} value={n}>{t("common.minutes", { n })}</option>)}</Select>
        </div>
        <ErrorNote message={error} />
        <Btn type="submit" className="self-start">{t("b8.tools.addButton")}</Btn>
      </form>
    </Surface>
  );
}

export function ReturnPlan({ closure, classId }: { closure: string; classId: string }) {
  const t = useT();
  const [data, setData] = useState<ReturnSummary | null>(null);
  useEffect(() => { continuityApi.returnSummary(closure, classId).then(setData, () => setData(null)); }, [closure, classId]);
  if (!data) return null;
  const catchUp = data.pupils.filter((p) => p.catch_up);
  const need = (n: string) => t(`b8.need.${n === "printed_pack" ? "printedPack" : n}`);
  return (
    <Surface glow className="p-5">
      <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.return.title")}</h2>
      <h3 className="font-semibold text-heading">{t("b8.return.taught")}</h3>
      {data.standards.length === 0 ? <p className="text-muted-foreground">{t("b8.return.noStandards")}</p> : <p dir="ltr" className="font-mono text-sm">{data.standards.map((s) => s.standard_code).join(", ")}</p>}
      <h3 className="mt-3 font-semibold text-heading">{t("b8.return.catchUp")}</h3>
      {catchUp.length === 0 ? <p className="text-muted-foreground">{t("b8.return.nobody")}</p> : (
        <ul>
          {catchUp.map((p) => <li key={p.pupil_id}>{p.name}: {t("b8.return.reached", { n: p.reached_days, of: data.school_days })}{p.needs.length > 0 && <span className="text-muted-foreground"> · {p.needs.map(need).join(t("common.listJoin"))}</span>}</li>)}
        </ul>
      )}
    </Surface>
  );
}
