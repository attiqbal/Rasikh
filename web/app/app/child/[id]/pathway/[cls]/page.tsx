"use client";

// A parent's view of their own child's learning pathway in one class, in the words the child
// sees, and the skills the child has secured. Shown only where the school allows it.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { PathwayView, SkillsView } from "@/components/pathway";
import { SubjectPicker, useSubject } from "@/components/subject-picker";
import { useLiveRefresh } from "@/lib/live-refresh";
import { pathwaysApi, type Pathway, type Skills } from "@/lib/pathways";
import { useLatest } from "@/lib/use-latest";

export default function ChildPathway({ params }: { params: Promise<{ id: string; cls: string }> }) {
  const { id, cls } = use(params);
  const t = useT();
  useTabTitle(t("pathways.child.title"));
  const [subject, setSubject] = useSubject();
  const latest = useLatest();
  const [p, setP] = useState<Pathway | null>(null);
  const [skills, setSkills] = useState<Skills | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    setP(null); setError(null);
    latest(pathwaysApi.child(id, cls, subject)).then(setP, () => setError(t("pathways.child.notShown")));
    pathwaysApi.childSkills(id, cls).then(setSkills, () => setSkills(null));
  }, [id, cls, subject, t, latest]);
  // Live: progress updates as new checks and practice come in, without reloading (item 21).
  useLiveRefresh(() => { latest(pathwaysApi.child(id, cls, subject)).then(setP, () => {}); });
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/child/${id}`} className="w-fit text-sm underline">{t("pathways.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("pathways.child.title")}</h1>
      <SubjectPicker value={subject} onChange={setSubject} />
      <ErrorNote message={error} />
      {!p && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {p && <PathwayView p={p} />}
      {skills && <SkillsView s={skills} />}
    </div>
  );
}
