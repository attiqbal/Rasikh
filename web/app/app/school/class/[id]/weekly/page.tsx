"use client";

// Rasikh 2031 B5: the teacher reviews this week's family messages for a class. Rasikh drafts each
// one from the week's learning; nothing reaches a family until the teacher approves it.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select, TextArea, Tick } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { familyApi, SUBJECTS, type ClassWeek, type LabelledStandard, type Tip, type Weekly } from "@/lib/family";

export default function ClassWeekly({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const [subject, setSubject] = useState<string>("arabic");
  const [week, setWeek] = useState<ClassWeek | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const fail = useCallback((e: unknown) => setError(e instanceof ApiError ? e.message : t("b5.loadFailed")), [t]);
  useEffect(() => { setWeek(null); familyApi.classWeek(id, subject).then(setWeek, fail); }, [id, subject, fail]);
  const label = (s: LabelledStandard) => (locale === "ar" ? s.text_ar : s.text_en ?? s.text_ar) ?? s.code ?? "";
  const drafts = week?.messages.filter((m) => m.status === "draft") ?? [];
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("b5.weekly.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("b5.weekly.title")}</h1>
      <p className="text-muted-foreground">{t("b5.weekly.intro")}</p>
      <label className="flex w-fit flex-col gap-1">
        <span className="text-sm font-medium">{t("b5.weekly.subject")}</span>
        <select className="min-h-11 rounded border px-3" value={subject} onChange={(e) => setSubject(e.target.value)}>
          {SUBJECTS.map((s) => <option key={s} value={s}>{t(`b5.subject.${s}`)}</option>)}
        </select>
      </label>
      <ErrorNote message={error} />
      {done && <p role="status" aria-live="polite">{done}</p>}
      <div className="flex flex-wrap gap-3">
        <Btn tone="outline" onClick={() => familyApi.build(id, subject).then(setWeek, fail)}>{t("b5.weekly.draft")}</Btn>
        <Btn disabled={drafts.length === 0} onClick={() => familyApi.approve(id, drafts.map((m) => m.id)).then((r) => {
          setDone(t("b5.weekly.approved", { n: r.approved }));
          return familyApi.classWeek(id, subject).then(setWeek);
        }, fail)}>{t("b5.weekly.approveAll", { n: drafts.length })}</Btn>
      </div>
      {!week ? <p className="text-muted-foreground">{t("common.loading")}</p> : week.messages.length === 0 ? (
        <p className="text-muted-foreground">{t("b5.weekly.none")}</p>
      ) : (
        <ul className="flex flex-col gap-3">
          {week.messages.map((m) => (
            <li key={m.id}><Surface className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-semibold text-heading">{m.pupil_name}</h2>
                <span className="text-sm">{t(`b5.status.${m.status ?? "draft"}`)}</span>
              </div>
              <p className="mt-2 text-sm">{t("b5.week.workedOn")} {m.worked_on.map(label).join("، ") || "—"}</p>
              <p className="text-sm">{t("b5.week.nextSteps")} {m.next_steps.map(label).join("، ") || "—"}</p>
              {m.tip && <p className="text-sm">{t("b5.week.atHome")} {locale === "ar" ? m.tip.ar : m.tip.en}</p>}
              {(m.note_ar || m.note_en) && <p dir="auto" className="mt-2 border-s-4 border-primary ps-3 text-sm">{(locale === "ar" ? m.note_ar : m.note_en) ?? m.note_ar ?? m.note_en}</p>}
              {m.status === "draft" && <WeeklyEdit key={`${m.id}-${m.note_ar}-${m.note_en}`} m={m} tips={week.tips} label={label} onSaved={() => familyApi.classWeek(id, subject).then(setWeek, fail)} />}
              {m.status === "draft" && (
                <Btn tone="quiet" className="mt-2" onClick={() => familyApi.skip(m.id).then(() => familyApi.classWeek(id, subject).then(setWeek), fail)}>{t("b5.weekly.skip")}</Btn>
              )}
            </Surface></li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** The teacher's own touch on a draft: which standards to name, the tip, and a note in both languages. */
function WeeklyEdit({ m, tips, label, onSaved }: { m: Weekly; tips: Tip[]; label: (s: LabelledStandard) => string; onSaved: () => void }) {
  const t = useT();
  const locale = useLocale();
  const [open, setOpen] = useState(false);
  const [worked, setWorked] = useState(m.worked_on.map((s) => s.standard_id));
  const [next, setNext] = useState(m.next_steps.map((s) => s.standard_id));
  const [tip, setTip] = useState(m.tip?.key ?? "");
  const [ar, setAr] = useState(m.note_ar ?? "");
  const [en, setEn] = useState(m.note_en ?? "");
  const [error, setError] = useState<string | null>(null);
  if (!open) return <Btn tone="outline" className="mt-3" onClick={() => setOpen(true)}>{t("b5.weekly.edit")}</Btn>;
  const flip = (list: string[], set: (v: string[]) => void, id: string) => set(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  async function save() {
    setError(null);
    // The server takes the note in the language it was written in, then the other language.
    const first = ar.trim() || en.trim() || null;
    const second = ar.trim() && en.trim() ? en.trim() : null;
    try {
      await familyApi.editWeekly(m.id, { worked_on: worked, next_steps: next, tip_key: tip || null, note: first, note_other: second });
      setOpen(false); onSaved();
    } catch (e) { setError(e instanceof ApiError ? e.message : t("screens.saveFailed")); }
  }
  return (
    <form className="mt-4 flex flex-col gap-4 border-t border-border pt-4" onSubmit={(e) => { e.preventDefault(); void save(); }}>
      {m.worked_on.length > 0 && <fieldset><legend className="font-medium">{t("b5.week.workedOn")}</legend>{m.worked_on.map((s) => <Tick key={s.standard_id} label={label(s)} checked={worked.includes(s.standard_id)} onChange={() => flip(worked, setWorked, s.standard_id)} />)}</fieldset>}
      {m.next_steps.length > 0 && <fieldset><legend className="font-medium">{t("b5.week.nextSteps")}</legend>{m.next_steps.map((s) => <Tick key={s.standard_id} label={label(s)} checked={next.includes(s.standard_id)} onChange={() => flip(next, setNext, s.standard_id)} />)}</fieldset>}
      <Select label={t("b5.week.atHome")} value={tip} onChange={(e) => setTip(e.target.value)}>
        <option value="">{t("b5.weekly.noTip")}</option>
        {tips.map((x) => <option key={x.key} value={x.key}>{locale === "ar" ? x.ar : x.en}</option>)}
      </Select>
      <div className="grid gap-4 md:grid-cols-2">
        <TextArea label={t("b5.weekly.noteAr")} lang="ar" dir="rtl" maxLength={300} value={ar} onChange={(e) => setAr(e.target.value)} />
        <TextArea label={t("b5.weekly.noteEn")} lang="en" dir="ltr" maxLength={300} value={en} onChange={(e) => setEn(e.target.value)} />
      </div>
      <ErrorNote message={error} />
      <div className="flex flex-wrap gap-2">
        <Btn type="submit">{t("b5.weekly.save")}</Btn>
        <Btn tone="quiet" onClick={() => setOpen(false)}>{t("screens.cancel")}</Btn>
      </div>
    </form>
  );
}
