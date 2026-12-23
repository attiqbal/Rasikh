"use client";

// A class's grades (Rasikh B3): the gradebook (no ranking, no class position) and catch-up and
// enrichment groups suggested from the teacher's own mastery bar.

import { use, useCallback, useEffect, useState } from "react";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { Competencies, Gradebook, Groups, type Names } from "@/components/b3-grades";
import { ApiError } from "@/lib/api";
import type { Labels } from "@/lib/rasikh";
import { schoolsApi, type ClassDetail } from "@/lib/schools";

export default function ClassGrades({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [labels, setLabels] = useState<Labels>({});
  const addLabels = useCallback((more: Labels) => setLabels((l) => ({ ...l, ...more })), []);
  useTabTitle(klass ? t("b3.gradesTitle", { name: klass.name }) : null);
  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("b3.notFound") : t("b3.loadFailed")));
  }, [id, t]);
  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const names: Names = new Map(klass.pupils.map((p) => [p.id, p.display_name]));
  return (
    <div className="flex flex-col gap-8">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b3.gradesTitle", { name: klass.name })}</h1>
      <Gradebook classId={id} names={names} />
      <Groups classId={id} names={names} labels={labels} addLabels={addLabels} />
      <Competencies classId={id} />
    </div>
  );
}
