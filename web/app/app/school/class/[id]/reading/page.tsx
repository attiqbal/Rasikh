"use client";

// Reading checks for one class, KG to grade 3 (P5): who is due a listen, each pupil's latest
// reading, and the one-minute check itself. Roster order; pupils are never ranked.

import { use, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { PageHead, useWhen } from "@/components/ui/page";
import { ReadingCheck, ReadingHistory } from "@/components/reading-check";
import { useT } from "@/components/i18n-provider";
import { fluencyApi } from "@/lib/fluency";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

export default function ReadingChecks({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const when = useWhen();
  const [open, setOpen] = useState<{ pupil: string; view: "check" | "history" } | null>(null);
  const { data, error, reload } = useLoad(() => fluencyApi.overview(id), [id]);
  const chosen = data?.pupils.find((p) => p.pupil_id === open?.pupil);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("reading.title")} intro={t("reading.intro")} back={{ href: `/app/school/class/${id}`, label: t("rasikh.teacher.backToClass") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : !data.for_this_grade ? <Surface className="p-6"><p>{t("reading.gradesOnly")}</p></Surface> : (
        <>
          {data.weeks.map((w) => <p key={w.id}>{t(w.level === "school" ? "reading.weekOpen" : "reading.weekOpenNational", { date: when(w.closes_at) })}</p>)}
          {chosen && open?.view === "check" && <ReadingCheck key={chosen.pupil_id} classId={id} pupil={chosen} kinds={data.kinds} weeks={data.weeks} onDone={() => void reload()} />}
          {chosen && open?.view === "history" && (
            <Surface className="p-6"><h2 className="mb-2 text-xl font-semibold text-heading">{chosen.name}</h2><ReadingHistory key={chosen.pupil_id} classId={id} pupil={chosen.pupil_id} /></Surface>
          )}
          <Surface className="p-6">
            <h2 className="mb-2 font-semibold text-heading">{t("reading.class")}</h2>
            {data.pupils.length === 0 && <p className="text-muted-foreground">{t("school.noPupils")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {data.pupils.map((p) => {
                const latest = data.kinds.filter((k) => p.latest[k]);
                return (
                  <li key={p.pupil_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <span>
                      <span className="font-medium text-heading">{p.name}</span>
                      {p.listen_due && <span className="ms-2 rounded-full border border-border px-2 text-xs">{t("reading.due")}</span>}
                      <span className="block text-sm text-muted-foreground">
                        {latest.map((k) => { const r = p.latest[k]!; return `${t(`reading.kind.${camel(k)}`)}: ${r.band ? t(`reading.band.${camel(r.band)}`) : t("reading.perMinute", { n: Math.round(r.per_minute ?? 0) })}`; }).join(" · ") || t("reading.none")}
                      </span>
                    </span>
                    <span className="flex gap-2">
                      <Btn tone={p.listen_due ? "primary" : "outline"} onClick={() => { setOpen({ pupil: p.pupil_id, view: "check" }); window.scrollTo({ top: 0 }); }} aria-label={t("reading.listenTo", { name: p.name })}>{t("reading.listen")}</Btn>
                      {latest.length > 0 && <Btn tone="quiet" onClick={() => { setOpen({ pupil: p.pupil_id, view: "history" }); window.scrollTo({ top: 0 }); }} aria-label={t("reading.historyOf", { name: p.name })}>{t("reading.history")}</Btn>}
                    </span>
                  </li>
                );
              })}
            </ul>
          </Surface>
          <p className="text-sm text-muted-foreground">{t("reading.placeholder")}</p>
        </>
      )}
    </div>
  );
}
