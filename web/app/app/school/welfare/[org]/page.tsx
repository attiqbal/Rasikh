"use client";

// The welfare team's page (Rasikh WS5), for the school's welfare team and leaders only: pupils on
// individual plans, plans due for review, and pupils whose practice has stopped or fallen. Practice
// here is a reason to check in with a child, never evidence, and nothing here leaves the school.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { reportsApi, type Json } from "@/lib/rasikh";

type Who = { pupil_id: string; plan_id?: string; subject?: string; level?: number; name: string; class: string; plan_level: number | null; review_on?: string; parent_agreed?: boolean };

export default function Welfare({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  useTabTitle(t("rasikh.welfare.title"));
  const [data, setData] = useState<Json | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    reportsApi.welfare(org).then(setData, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [org, t]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;

  const list = (key: string) => (data[key] as Who[]) ?? [];
  const block = (title: string, rows: Who[], extra?: (w: Who) => string) => (
    <Card>
      <h2 className="mb-2 text-xl font-semibold text-heading">{title}</h2>
      {rows.length === 0 ? <p className="text-muted-foreground">{t("rasikh.welfare.nobody")}</p> : (
        <ul className="flex flex-col gap-1">
          {rows.map((w) => (
            <li key={w.plan_id ?? w.pupil_id}>
              <span className="font-semibold text-heading">{w.name}</span>{" "}
              <span className="text-sm text-muted-foreground">{w.class}{w.subject ? ` · ${subjectName(w.subject)}` : ""}{(w.level ?? w.plan_level) ? ` · ${t("rasikh.plans.level", { n: w.level ?? w.plan_level ?? 1 })}` : ""}{extra ? ` · ${extra(w)}` : ""}</span>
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
      {block(t("rasikh.welfare.individualPlans"), list("individual_plans"),
        (w) => (w.parent_agreed ? t("rasikh.welfare.parentAgreed") : t("rasikh.plans.awaitingParent")))}
      {block(t("rasikh.welfare.reviewsDue"), list("reviews_due"), (w) => (w.review_on ? day(w.review_on, locale) : ""))}
      {block(t("rasikh.welfare.noPractice", { days: Number(data.no_practice_for_days ?? 14) }), list("no_recent_practice"))}
      {block(t("rasikh.welfare.falling"), list("practice_falling"))}
      <Note>{t("rasikh.welfare.checkinNotBuilt")}</Note>
    </div>
  );
}
