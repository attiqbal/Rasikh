"use client";

// A pupil's own learning pathway in one class: progress by mastery, next steps, every step with
// what to do and where to learn it, and the skills they have secured. Theirs alone.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { PathwayView, SkillsView } from "@/components/pathway";
import { SubjectPicker, useSubject } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { continuityApi } from "@/lib/continuity";
import { useLiveRefresh } from "@/lib/live-refresh";
import { pathwaysApi, type Pathway, type Skills } from "@/lib/pathways";
import { useLatest } from "@/lib/use-latest";

export default function MyPathway({ params }: { params: Promise<{ cls: string }> }) {
  const { cls } = use(params);
  const t = useT();
  useTabTitle(t("pathways.mine.title"));
  const [subject, setSubject] = useSubject();
  const latest = useLatest();
  const [p, setP] = useState<Pathway | null>(null);
  const [skills, setSkills] = useState<Skills | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    setP(null); setError(null);
    latest(pathwaysApi.mine(cls, subject)).then(setP, (e) => setError(e instanceof ApiError && e.status === 422 ? e.message : t("rasikh.loadFailed")));
    pathwaysApi.mySkills(cls).then(setSkills, () => setSkills(null));
  }, [cls, subject, t, latest]);
  // Live: progress updates as new checks and practice come in, without reloading (item 21).
  useLiveRefresh(() => { latest(pathwaysApi.mine(cls, subject)).then(setP, () => {}); });
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/pupil" className="w-fit text-sm underline">{t("pathways.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("pathways.mine.title")}</h1>
      <SubjectPicker value={subject} onChange={setSubject} />
      <ErrorNote message={error} />
      {!p && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {p && <PathwayView p={p} onJoin={(id) => {
        continuityApi.join(id).then(({ url }) => window.open(url, "_blank", "noopener"),
          (e) => setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed")));
      }} />}
      {skills && <SkillsView s={skills} />}
    </div>
  );
}
