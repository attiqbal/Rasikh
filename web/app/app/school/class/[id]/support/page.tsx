"use client";

// Who may need help in this class (Rasikh 2031 B9): explained early-warning flags with a staff
// follow-up, and the live class pulse. Class staff only.

import { use, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ClassSupportNeeds } from "@/components/support/class-needs";
import { ClassPulse, EarlyWarning } from "@/components/early-warning";
import { ApiError } from "@/lib/api";
import { schoolsApi, type ClassDetail } from "@/lib/schools";

export default function ClassSupport({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const names = new Map(klass.pupils.map((p) => [p.id, p.display_name]));
  return (
    <div className="flex flex-col gap-10">
      <PageHead title={t("b9.ew.pageTitle", { name: klass.name })} />
      <ClassSupportNeeds classId={id} names={names} />
      <ClassPulse classId={id} names={names} />
      <EarlyWarning classId={id} roster={klass.pupils.map((p) => p.id)} names={names} />
    </div>
  );
}
