"use client";

// One subject choice for every learning and report screen. It opens on what the person teaches or
// last worked on; a subject they choose themselves is remembered on this device instead.

import { useCallback, useEffect, useRef, useState } from "react";
import { useT } from "@/components/i18n-provider";
import { get } from "@/lib/api";
import { schoolYear } from "@/lib/schools";
import { isLoopSubject, LOOP_SUBJECTS, mostTaught, type LoopSubject } from "@/lib/subjects";
import { askSchoolMe } from "@/lib/school-me";
import { timetableApi } from "@/lib/timetable";

const KEY = "rasikh.subject";

let start: Promise<LoopSubject> | null = null;
/** What the person last set or worked on, else the subject they teach most, else Arabic. */
function startSubject(): Promise<LoopSubject> {
  return start ??= (async () => {
    const { subject } = await get<{ subject: string | null }>("/loop/start-subject");
    if (isLoopSubject(subject)) return subject;
    // Only a teacher has a week of their own lessons to judge by. Asking for everyone else
    // (leaders, the welfare team, parents) was a request that could only answer "not found".
    const me = await askSchoolMe();
    if (!me?.memberships.some((m) => m.role === "teacher")) return "arabic";
    const week = await timetableApi.me(schoolYear());
    return week.role === "teacher" ? mostTaught(week.lessons.map((l) => l.subject.code)) ?? "arabic" : "arabic";
  })().catch((): LoopSubject => { start = null; return "arabic"; });
}

export function useSubject(): [LoopSubject, (s: string) => void] {
  const [subject, setSubject] = useState<LoopSubject>("arabic");
  useEffect(() => {
    let live = true;
    try { const s = window.localStorage.getItem(KEY); if (isLoopSubject(s)) { setSubject(s); return; } } catch { /* storage is off */ }
    void startSubject().then((s) => { if (live) setSubject(s); });
    return () => { live = false; };
  }, []);
  const choose = useCallback((s: string) => {
    if (!isLoopSubject(s)) return;
    start = Promise.resolve(s);
    setSubject(s);
    try { window.localStorage.setItem(KEY, s); } catch { /* storage is off: the choice lasts for this page */ }
  }, []);
  return [subject, choose];
}

/** A form's own subject choice: it opens on the same subject as the other screens, but choosing
 *  another one here stays in this form. `when` false keeps the value given (an edit). */
export function useFormSubject(first = "arabic", when = true): [string, (s: string) => void] {
  const [subject, setSubject] = useState(first);
  const touched = useRef(!when);
  useEffect(() => {
    if (touched.current) return;
    let live = true;
    let saved: string | null = null;
    try { saved = window.localStorage.getItem(KEY); } catch { /* storage is off */ }
    void (isLoopSubject(saved) ? Promise.resolve(saved) : startSubject()).then((s) => { if (live && !touched.current) setSubject(s); });
    return () => { live = false; };
  }, []);
  return [subject, useCallback((s: string) => { touched.current = true; setSubject(s); }, [])];
}

export function useSubjectName(): (code: string) => string {
  const t = useT();
  return (code) => t(`b7.subjects.${code === "qatar_history" ? "qatarHistory" : code}`);
}

export function SubjectPicker({ value, onChange, only }: { value: string; onChange: (s: string) => void; only?: readonly string[] }) {
  const t = useT();
  const name = useSubjectName();
  return (
    <label className="flex w-fit max-w-full flex-wrap items-center gap-2">
      <span>{t("pathways.subject")}</span>
      <select className="min-h-11 max-w-full rounded-sm border border-border bg-surface-1 px-3" value={value} onChange={(e) => onChange(e.target.value)}>
        {(only ?? LOOP_SUBJECTS).map((s) => <option key={s} value={s}>{name(s)}</option>)}
      </select>
    </label>
  );
}
