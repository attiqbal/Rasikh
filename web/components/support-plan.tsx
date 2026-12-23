"use client";

// One open support plan with everything its keepers can do (Rasikh WS5): review it with new actions
// and a new date, change its level, record that the parents agreed, close it with a reason, and read
// its history. The server decides who may do what; `can_change` and `is_welfare` only hide what
// would be refused. A plan is about learning actions and never a label shown to a child.

import { useState, type FormEvent } from "react";
import { Button, ErrorNote, Field } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { day } from "@/components/rasikh";
import { useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { camel, reportsApi, type Plan, type PlanEvent } from "@/lib/rasikh";

type Panel = "review" | "level" | "agreed" | "close" | "history";
const REASONS = ["met", "moved_school", "escalated", "other"] as const;
const select = "min-h-12 w-full rounded-sm border border-border bg-background px-3";

export function PlanItem({ plan, extra, onChanged }: { plan: Plan; extra?: string; onChanged: () => Promise<void> | void }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [panel, setPanel] = useState<Panel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [actions, setActions] = useState(plan.actions);
  const [review, setReview] = useState("");
  const [level, setLevel] = useState(plan.level);
  const [agreed, setAgreed] = useState("");
  const [reason, setReason] = useState<(typeof REASONS)[number]>("met");
  const [history, setHistory] = useState<PlanEvent[] | null>(null);

  async function toggle(p: Panel) {
    setError(null);
    setPanel(panel === p ? null : p);
    if (p === "history" && panel !== p) {
      try { setHistory(await reportsApi.planHistory(plan.plan_id)); } catch { setError(t("rasikh.loadFailed")); }
    }
  }
  async function save(e: FormEvent, action: () => Promise<unknown>) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await action();
      setPanel(null);
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError && err.status !== 404 ? err.message : t("rasikh.saveFailed"));
    } finally { setBusy(false); }
  }

  const tabs: [Panel, string, boolean][] = [
    ["review", t("rasikh.plans.review"), plan.can_change === true],
    ["level", t("rasikh.plans.changeLevel"), plan.is_welfare === true],
    ["agreed", t("rasikh.plans.recordAgreement"), plan.is_welfare === true && plan.level >= 2],
    ["close", t("rasikh.plans.close"), plan.can_change === true],
    ["history", t("rasikh.plans.history"), plan.is_welfare === true],
  ];
  const id = `plan-${plan.plan_id}`;
  return (
    <li className="flex flex-col gap-1 border-t border-hairline pt-3 first:border-t-0 first:pt-0">
      <span className="font-semibold text-heading">{plan.name || "?"} · {extra ? `${extra} · ` : ""}{subjectName(plan.subject)} · {t("rasikh.plans.level", { n: plan.level })}</span>
      <span className="text-sm">{plan.actions}</span>
      <span className="text-xs text-muted-foreground">
        {t("rasikh.plans.reviewOn", { date: day(plan.review_on, locale) })}
        {plan.awaiting_parent_agreement ? ` · ${t("rasikh.plans.awaitingParent")}` : plan.parent_agreed_on ? ` · ${t("rasikh.plans.agreedOn", { date: day(plan.parent_agreed_on, locale) })}` : ""}
      </span>
      {plan.can_change === false && <span className="text-xs text-muted-foreground">{t("rasikh.plans.welfareKeeps")}</span>}
      <div className="flex flex-wrap gap-x-4">
        {tabs.filter(([, , ok]) => ok).map(([p, label]) => (
          <button key={p} type="button" className="min-h-11 underline" aria-expanded={panel === p} aria-controls={id} onClick={() => void toggle(p)}>{label}</button>
        ))}
      </div>
      <div id={id} className="flex flex-col gap-3">
        <ErrorNote message={error} />
        {panel === "review" && (
          <form className="flex flex-col gap-3" onSubmit={(e) => save(e, () => reportsApi.reviewPlan(plan.plan_id, { actions, review_on: review }))}>
            <Field label={t("rasikh.plans.actions")} required maxLength={500} value={actions} onChange={(e) => setActions(e.target.value)} />
            <Field label={t("rasikh.plans.nextReview")} type="date" required value={review} onChange={(e) => setReview(e.target.value)} />
            <Button className="self-start" disabled={busy}>{t("rasikh.plans.saveReview")}</Button>
          </form>
        )}
        {panel === "level" && (
          <form className="flex flex-col gap-3" onSubmit={(e) => save(e, () => reportsApi.planLevel(plan.plan_id, level))}>
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.plans.levelLabel")}</span>
              <select value={level} onChange={(e) => setLevel(Number(e.target.value))} className={select}>
                {[1, 2, 3].map((n) => <option key={n} value={n}>{t(`rasikh.plans.levelName${n}`)}</option>)}
              </select>
            </label>
            {level >= 2 && level !== plan.level && <p className="text-sm text-muted-foreground">{t("rasikh.plans.agreementAgain")}</p>}
            <Button className="self-start" disabled={busy || level === plan.level}>{t("rasikh.plans.saveLevel")}</Button>
          </form>
        )}
        {panel === "agreed" && (
          <form className="flex flex-col gap-3" onSubmit={(e) => save(e, () => reportsApi.planAgreed(plan.plan_id, agreed))}>
            <Field label={t("rasikh.plans.agreedDate")} type="date" required value={agreed} onChange={(e) => setAgreed(e.target.value)} />
            <Button className="self-start" disabled={busy}>{t("rasikh.plans.saveAgreement")}</Button>
          </form>
        )}
        {panel === "close" && (
          <form className="flex flex-col gap-3" onSubmit={(e) => save(e, () => reportsApi.closePlan(plan.plan_id, reason))}>
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.plans.whyClose")}</span>
              <select value={reason} onChange={(e) => setReason(e.target.value as typeof reason)} className={select}>
                {REASONS.map((r) => <option key={r} value={r}>{t(`rasikh.plans.closed.${camel(r)}`)}</option>)}
              </select>
            </label>
            <Button className="self-start" disabled={busy}>{t("rasikh.plans.closeButton")}</Button>
          </form>
        )}
        {panel === "history" && history && (
          <ul className="flex flex-col gap-1 text-sm">
            {history.map((e, i) => (
              <li key={i}>{day(e.at, locale)}: {eventText(e, t, locale)}{e.by_name && <span className="text-muted-foreground"> · <bdi>{e.by_name}</bdi></span>}</li>
            ))}
          </ul>
        )}
      </div>
    </li>
  );
}

export type PlanPupil = { pupil_id: string; name: string; class_id: string; class?: string };

/** Open a plan. A class teacher may open level 1; the welfare team and leaders open any level. */
export function OpenPlan({ heading, pupils, subject, onOpened }: { heading: string; pupils: PlanPupil[]; subject: string; onOpened: () => Promise<void> | void }) {
  const t = useT();
  const [pupil, setPupil] = useState("");
  const [level, setLevel] = useState(1);
  const [actions, setActions] = useState("");
  const [review, setReview] = useState("");
  const [error, setError] = useState<string | null>(null);
  async function open(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const who = pupils.find((p) => p.pupil_id === pupil);
    if (!who) return;
    try {
      await reportsApi.openPlan(who.class_id, { pupil_id: pupil, subject, level, actions, review_on: review, standard_ids: [] });
      setActions("");
      setPupil("");
      await onOpened();
    } catch (err) {
      setError(err instanceof ApiError && err.status === 404 && level > 1 ? t("rasikh.plans.levelNotYours") : err instanceof ApiError ? err.message : t("rasikh.saveFailed"));
    }
  }
  return (
    <form onSubmit={open} className="flex flex-col gap-3">
      <h3 className="font-semibold text-heading">{heading}</h3>
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.teacher.pupil")}</span>
        <select required value={pupil} onChange={(e) => setPupil(e.target.value)} className={select}>
          <option value="">{t("rasikh.plans.choosePupil")}</option>
          {[...pupils].sort((a, b) => a.name.localeCompare(b.name)).map((p) => <option key={p.pupil_id} value={p.pupil_id}>{p.class ? `${p.name} (${p.class})` : p.name}</option>)}
        </select>
      </label>
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.plans.levelLabel")}</span>
        <select value={level} onChange={(e) => setLevel(Number(e.target.value))} className={select}>
          {[1, 2, 3].map((n) => <option key={n} value={n}>{t(`rasikh.plans.levelName${n}`)}</option>)}
        </select>
      </label>
      <Field label={t("rasikh.plans.actions")} required maxLength={500} value={actions} onChange={(e) => setActions(e.target.value)} />
      <Field label={t("rasikh.plans.reviewDate")} type="date" required value={review} onChange={(e) => setReview(e.target.value)} />
      <ErrorNote message={error} />
      <Button className="self-start">{t("rasikh.plans.openButton")}</Button>
    </form>
  );
}

function eventText(e: PlanEvent, t: ReturnType<typeof useT>, locale: string): string {
  const d = e.detail as { old?: number; new?: number; level?: number; review_on?: string; on?: string; reason?: string };
  switch (e.kind) {
    case "opened": return t("rasikh.plans.event.opened");
    case "level_changed": return t("rasikh.plans.event.levelChanged", { from: d.old ?? "?", to: d.new ?? "?" });
    case "reviewed": return t("rasikh.plans.event.reviewed", { date: d.review_on ? day(d.review_on, locale) : "?" });
    case "parent_agreed": return t("rasikh.plans.event.parentAgreed", { date: d.on ? day(d.on, locale) : "?" });
    case "closed": return t("rasikh.plans.event.closed", { reason: d.reason ? t(`rasikh.plans.closed.${camel(d.reason)}`) : "" });
    default: return e.kind;
  }
}
