"use client";

// Qualifying-exam preparation for one class (Rasikh 2031, B10, D3): the teacher says which pupils
// prepare for which exam. No scores and no predictions are shown.

import { use, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Select } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { b10Api } from "@/lib/b10";
import { useLoad } from "@/lib/use-load";

export default function ClassExamPrep({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const { data, error, act } = useLoad(async () => ({ ...(await b10Api.classPrep(id)), ...(await b10Api.exams()) }), [id]);
  const [exam, setExam] = useState("");
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const label = (e: { name_ar: string; name_en: string }) => (locale === "ar" ? e.name_ar : e.name_en);
  const ready = data.exams.filter((e) => e.available);
  const chosen = exam || ready[0]?.code || "";
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("schoolNav.examPrep")} intro={locale === "ar" ? data.guidance_ar : data.guidance_en} />
      <ErrorNote message={error} />
      <Card>
        {ready.length === 0 ? <p>{t("prep.none")}</p> : (
          <>
            <Select label={t("prep.exam")} value={chosen} onChange={(e) => setExam(e.target.value)}>
              {ready.map((e) => <option key={e.code} value={e.code}>{label(e)}</option>)}
            </Select>
            <ul className="mt-4">
              {data.pupils.map((p) => {
                const on = p.enrolments.find((x) => x.exam_code === chosen);
                return (
                  <li key={p.pupil_id} className="flex min-h-12 flex-wrap items-center justify-between gap-3 border-b border-hairline py-1 last:border-0">
                    <span>{p.name}{on && <span className="text-sm text-muted-foreground"> · {t("prep.on")}</span>}</span>
                    {on ? <Btn tone="quiet" onClick={() => act(() => b10Api.endPrep(on.id))}>{t("prep.end")}</Btn>
                      : <Btn tone="outline" onClick={() => act(() => b10Api.enrol(p.pupil_id, chosen))}>{t("prep.start")}</Btn>}
                  </li>
                );
              })}
            </ul>
          </>
        )}
        <p className="mt-4 text-sm text-muted-foreground">{t("prep.later", { exams: data.exams.filter((e) => !e.available).map(label).join(t("common.listJoin")) })}</p>
      </Card>
    </div>
  );
}
