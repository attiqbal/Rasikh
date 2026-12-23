"use client";
// What a class's teacher needs to know before the lesson: the goals and accommodations of their
// pupils' agreed individual plans, and who is exempt from a compulsory subject. Never why.

import { PlanRead } from "@/components/support/plan-sections";
import { useT } from "@/components/i18n-provider";
import { camel } from "@/lib/rasikh";
import { exemptionsApi, plansApi } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

export function ClassSupportNeeds({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  // Leaders who do not teach the class get a 404 for plans here: they have the school's list.
  const plans = useLoad(() => plansApi.klass(classId).catch(() => []), [classId]).data;
  const exempt = useLoad(() => exemptionsApi.klass(classId).catch(() => []), [classId]).data;
  if (!plans?.length && !exempt?.length) return null;
  return (
    <section aria-labelledby="needs" className="flex flex-col gap-3">
      <h2 id="needs" className="text-2xl font-semibold text-heading">{t("support.classTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("support.classIntro")}</p>
      {plans?.map((p) => (
        <details key={p.plan_id} className="rounded-lg bg-card p-5">
          <summary className="min-h-11 cursor-pointer font-semibold text-heading">{t("plans.of", { name: p.pupil ?? "" })}</summary>
          <div className="mt-3"><PlanRead format={p.format} sections={p.sections} heading="h4" /></div>
        </details>
      ))}
      {!!exempt?.length && (
        <div className="rounded-lg bg-card p-5">
          <h3 className="mb-2 font-semibold text-heading">{t("exemptions.title")}</h3>
          <ul className="flex flex-col gap-1">
            {exempt.map((x) => <li key={`${x.pupil_id}-${x.subject}`}>{names.get(x.pupil_id) ?? ""} · {t(`exemptions.subject.${camel(x.subject)}`)}</li>)}
          </ul>
        </div>
      )}
    </section>
  );
}
