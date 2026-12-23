"use client";

// One individual plan (B6, LIC-7): the welfare team writes it, moves it through the school's or
// the ministry's approval, and prints it to send. Leaders read it. Opening a plan is logged.

import { use, useState } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, TextArea } from "@/components/ui/page";
import { Note, day } from "@/components/rasikh";
import { useSaySupport } from "@/components/support/bits";
import { PlanRead, PlanWrite, tidy, unfinished, useLabel } from "@/components/support/plan-sections";
import { useLocale, useT } from "@/components/i18n-provider";
import { camel } from "@/lib/rasikh";
import { plansApi, type Plan, type PlanStatus, type Sections } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

export default function PlanPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, reload } = useLoad(() => plansApi.one(id), [id]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return <PlanView key={`${data.status}-${data.version}`} plan={data} reload={reload} />;
}

function PlanView({ plan, reload }: { plan: Plan & { organisation_id?: string }; reload: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const say = useSaySupport();
  const label = useLabel();
  const editable = !!plan.can_manage && (plan.status === "draft" || plan.status === "returned");
  const [sections, setSections] = useState<Sections>(plan.sections);
  const [review, setReview] = useState(plan.review_on ?? "");
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [note, setNote] = useState("");
  const [reference, setReference] = useState("");
  const [asking, setAsking] = useState<PlanStatus | null>(null);

  const body = tidy(plan.format, sections);
  const half = unfinished(plan.format, sections);
  const missing = plan.format.filter((s) => s.required && !body[s.key]);

  async function save(): Promise<boolean> {
    setError(null);
    setSaved(false);
    if (half) { setError(t("plans.halfRow")); return false; }
    try { await plansApi.edit(plan.plan_id, body, review || null); setSaved(true); return true; }
    catch (e) { setError(say(e)); return false; }
  }
  async function move(to: PlanStatus) {
    setError(null);
    try {
      if (editable && to === "ready" && !(await save())) return;
      await plansApi.move(plan.plan_id, to, { note: note.trim() || undefined, reference: reference.trim() || undefined });
      await reload();
    } catch (e) { setError(say(e)); }
  }
  const step = (to: PlanStatus, text: string, tone: "primary" | "outline" = "primary", off = false) =>
    <Btn tone={tone} disabled={off} onClick={() => move(to)}>{text}</Btn>;

  return (
    <div className="flex flex-col gap-6">
      <div className="print:hidden">
        <PageHead title={t("plans.of", { name: plan.pupil ?? "" })} back={{ href: `/app/school/plans/${plan.organisation_id}`, label: t("plans.back") }} />
      </div>
      <h1 className="hidden text-2xl font-bold print:block">{t("plans.of", { name: plan.pupil ?? "" })}</h1>
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-muted-foreground">
        <span className="rounded-full border border-border px-3">{t(`plans.status.${plan.status}`)}</span>
        {plan.need_area && <span>{t(`plans.need.${camel(plan.need_area)}`)}</span>}
        {plan.voucher && <span>{t("plans.voucher")}</span>}
        <span>{t("plans.version", { n: plan.version })}</span>
        {plan.review_on && <span>{t("plans.reviewOn", { date: day(plan.review_on, locale) })}</span>}
        {plan.decision_reference && <span>{t("plans.ministryRef")} <bdi dir="ltr">{plan.decision_reference}</bdi></span>}
      </p>
      {plan.placeholder_format && <Note>{t("plans.placeholder")}</Note>}
      {plan.status === "returned" && plan.history && (
        <Card><p className="font-semibold text-heading">{t("plans.returnedWhy")}</p><p dir="auto">{plan.history.filter((h) => h.status === "returned" && h.note).at(-1)?.note}</p></Card>
      )}

      <Card>
        {editable ? (
          <div className="flex flex-col gap-6">
            <PlanWrite format={plan.format} value={sections} onChange={(s) => { setSections(s); setSaved(false); }} />
            <div className="max-w-xs"><Field label={t("plans.reviewLabel")} type="date" value={review} onChange={(e) => { setReview(e.target.value); setSaved(false); }} /></div>
          </div>
        ) : Object.keys(plan.sections).length > 0 ? <PlanRead format={plan.format} sections={plan.sections} /> : <p className="text-muted-foreground">{t("plans.empty")}</p>}
      </Card>

      <ErrorNote message={error} />
      <p role="status" className={saved ? "print:hidden" : "sr-only"}>{saved ? t("plans.saved") : ""}</p>
      <div className="flex flex-col gap-4 print:hidden">
        {editable && missing.length > 0 && <p className="text-sm text-muted-foreground">{t("plans.stillNeeds", { list: missing.map(label).join(locale === "ar" ? "، " : ", ") })}</p>}
        <div className="flex flex-wrap gap-3">
          {editable && <Btn tone="outline" onClick={save}>{t("plans.save")}</Btn>}
          {plan.can_manage && plan.status === "draft" && step("ready", t("plans.agree"), "primary", missing.length > 0)}
          {plan.can_manage && plan.status === "ready" && (plan.voucher ? step("submitted", t("plans.submitted")) : step("approved", t("plans.approve")))}
          {plan.can_manage && plan.status === "ready" && step("draft", t("plans.reopen"), "outline")}
          {plan.can_manage && plan.status === "submitted" && <Btn onClick={() => setAsking("approved")}>{t("plans.ministryYes")}</Btn>}
          {plan.can_manage && plan.status === "submitted" && <Btn tone="outline" onClick={() => setAsking("returned")}>{t("plans.ministryNo")}</Btn>}
          <Btn tone="outline" onClick={() => window.print()}>{t("plans.print")}</Btn>
          {plan.can_manage && plan.status !== "ended" && <Btn tone="quiet" onClick={() => setAsking("ended")}>{t("plans.end")}</Btn>}
        </div>
        {asking && (
          <Card>
            <div className="flex flex-col gap-4">
              {asking === "approved"
                ? <Field label={t("plans.refLabel")} dir="ltr" maxLength={80} value={reference} onChange={(e) => setReference(e.target.value)} />
                : <TextArea label={t(asking === "ended" ? "plans.endWhy" : "plans.returnedNote")} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} />}
              <div className="flex flex-wrap gap-3">
                <Btn tone={asking === "ended" ? "danger" : "primary"} disabled={asking === "approved" ? !reference.trim() : !note.trim()} onClick={() => move(asking)}>{t(`plans.confirm.${asking}`)}</Btn>
                <Btn tone="quiet" onClick={() => setAsking(null)}>{t("screens.cancel")}</Btn>
              </div>
            </div>
          </Card>
        )}
        {plan.history && (
          <details className="rounded-lg bg-card p-5">
            <summary className="min-h-11 cursor-pointer font-semibold text-heading">{t("plans.history")}</summary>
            <ol className="mt-3 flex flex-col gap-2">
              {plan.history.map((h, i) => (
                <li key={i} className="text-sm">
                  {day(h.at, locale)} · {t(h.kind === "status" ? `plans.status.${h.status}` : `plans.event.${h.kind}`)}
                  {h.note && <p dir="auto" className="text-muted-foreground">{h.note}</p>}
                </li>
              ))}
            </ol>
          </details>
        )}
      </div>
    </div>
  );
}
