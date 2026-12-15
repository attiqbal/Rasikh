"use client";

// Rasikh 2031 B5: the teacher reviews this week's family messages for a class. Rasikh drafts each
// one from the week's learning; nothing reaches a family until the teacher approves it.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { familyApi, SUBJECTS, type ClassWeek, type LabelledStandard } from "@/lib/family";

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
