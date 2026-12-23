"use client";

// One subject choice for every learning and report screen. The last subject chosen is remembered
// on this device, so a maths teacher picks maths once.

import { useCallback, useEffect, useState } from "react";
import { useT } from "@/components/i18n-provider";
import { isLoopSubject, LOOP_SUBJECTS, type LoopSubject } from "@/lib/subjects";

const KEY = "rasikh.subject";

export function useSubject(): [LoopSubject, (s: string) => void] {
  const [subject, setSubject] = useState<LoopSubject>("arabic");
  useEffect(() => {
    try { const s = window.localStorage.getItem(KEY); if (isLoopSubject(s)) setSubject(s); } catch { /* storage is off: start with Arabic */ }
  }, []);
  const choose = useCallback((s: string) => {
    if (!isLoopSubject(s)) return;
    setSubject(s);
    try { window.localStorage.setItem(KEY, s); } catch { /* storage is off: the choice lasts for this page */ }
  }, []);
  return [subject, choose];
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
