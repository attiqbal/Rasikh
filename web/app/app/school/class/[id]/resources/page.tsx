"use client";

// The class's resources tab (Rasikh B2), for its teachers and the school's leaders.

import { use, useEffect, useState } from "react";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { ClassResourcesSection } from "@/components/b2-lessons";
import { ApiError } from "@/lib/api";
import { schoolsApi, type ClassDetail } from "@/lib/schools";

export default function ClassClassResourcesSectionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(klass ? `${t("b2.resources.title")} · ${klass.name}` : null);
  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return <ClassResourcesSection classId={id} orgId={klass.organisation_id} className={klass.name} />;
}
