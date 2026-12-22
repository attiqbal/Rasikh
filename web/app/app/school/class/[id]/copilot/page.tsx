"use client";

// The class's teacher copilot (Rasikh 2031 B9): drafts the teacher edits and keeps, sets of
// drafts after sign-off, and what pupils asked the AI in this class.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { CopilotPanel } from "@/components/copilot";
import { ApiError } from "@/lib/api";
import { schoolsApi, type ClassDetail } from "@/lib/schools";

export default function ClassCopilot({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-4">
      <PageHead title={t("b9.copilot.pageTitle", { name: klass.name })} />
      <Link href={`/app/ai-lab/prompts/${id}`} className="w-fit underline">{t("b11.prompts.teacherLink")}</Link>
      <CopilotPanel classId={id} names={new Map(klass.pupils.map((p) => [p.id, p.display_name]))} />
    </div>
  );
}
