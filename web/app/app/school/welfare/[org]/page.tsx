"use client";

// The welfare team's page (Rasikh WS5), for the school's welfare team and leaders only: pupils on
// individual plans, plans due for review, and pupils whose practice has stopped or fallen. Practice
// here is a reason to check in with a child, never evidence, and nothing here leaves the school.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { Note } from "@/components/rasikh";
import { OpenPlan, PlanItem, type PlanPupil } from "@/components/support-plan";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { CheckInLink } from "@/components/wellbeing-checkin";
import { ApiError } from "@/lib/api";
import { reportsApi, type Json, type Plan } from "@/lib/rasikh";

type Who = { pupil_id: string; name: string; class: string; plan_level: number | null };

export default function Welfare({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  useTabTitle(t("rasikh.welfare.title"));
  const subjectName = useSubjectName();
  const [subject, setSubject] = useSubject();
  const [data, setData] = useState<Json | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => reportsApi.welfare(org).then(setData, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed"))), [org, t]);
  useEffect(() => { void load(); }, [load]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;

  const list = (key: string) => (data[key] as Who[]) ?? [];
  const plans = (title: string, key: string) => {
    const rows = (data[key] as (Plan & { class: string })[]) ?? [];
    return (
      <Card>
        <h2 className="mb-2 text-xl font-semibold text-heading">{title}</h2>
        {rows.length === 0 ? <p className="text-muted-foreground">{t("rasikh.welfare.nobody")}</p> : (
          <ul className="flex flex-col gap-3">
            {rows.map((p) => <PlanItem key={`${p.plan_id}-${p.review_on}-${p.level}`} plan={p} extra={p.class} onChanged={load} />)}
          </ul>
        )}
      </Card>
    );
  };
  const block = (title: string, rows: Who[]) => (
    <Card>
      <h2 className="mb-2 text-xl font-semibold text-heading">{title}</h2>
      {rows.length === 0 ? <p className="text-muted-foreground">{t("rasikh.welfare.nobody")}</p> : (
        <ul className="flex flex-col gap-1">
          {rows.map((w) => (
            <li key={w.pupil_id}>
              <span className="font-semibold text-heading">{w.name}</span>{" "}
              <span className="text-sm text-muted-foreground">{w.class}{w.plan_level ? ` · ${t("rasikh.plans.level", { n: w.plan_level })}` : ""}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("rasikh.welfare.title")}</h1>
      <Note>{t("rasikh.welfare.intro")}</Note>
      <CheckInLink org={org} />
      {plans(t("rasikh.welfare.reviewsDue"), "reviews_due")}
      {plans(t("rasikh.welfare.individualPlans"), "individual_plans")}
      {plans(t("rasikh.welfare.classPlans"), "class_plans")}
      <Card>
        <div className="mb-3"><SubjectPicker value={subject} onChange={setSubject} /></div>
        <OpenPlan heading={t("rasikh.plans.openIn", { subject: subjectName(subject) })} subject={subject} pupils={(data.pupils as PlanPupil[]) ?? []} onOpened={load} />
      </Card>
      {block(t("rasikh.welfare.noPractice", { days: Number(data.no_practice_for_days ?? 14) }), list("no_recent_practice"))}
      {block(t("rasikh.welfare.falling"), list("practice_falling"))}
    </div>
  );
}
