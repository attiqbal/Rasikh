"use client";

// Live lessons for one class, on any day (Rasikh 2031, B8).

import { use, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { LiveTeacher } from "@/components/live-lessons";
import { schoolsApi, type ClassDetail } from "@/lib/schools";

export default function ClassLive({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { schoolsApi.klass(id).then(setKlass, () => setFailed(true)); }, [id]);
  if (failed) return <ErrorNote message={t("rasikh.notFound")} />;
  if (!klass) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-8">
      <PageHead title={t("live.classTitle", { name: klass.name })} intro={t("live.intro")} />
      <LiveTeacher classId={id} orgId={klass.organisation_id} className={klass.name} names={new Map(klass.pupils.map((p) => [p.id, p.display_name]))} />
    </div>
  );
}
