"use client";

// A parent's view of their child's readiness, only where the education authority allows it.

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { OwnReadinessView } from "@/components/readiness";
import { useT } from "@/components/i18n-provider";
import { readinessApi } from "@/lib/readiness";
import { useLoad } from "@/lib/use-load";

export default function ChildReadiness({ params }: { params: Promise<{ id: string; cls: string }> }) {
  const { id, cls } = use(params);
  const t = useT();
  const { data, error } = useLoad(() => readinessApi.child(id, cls), [id, cls]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("readiness.title")} back={{ href: `/app/child/${id}`, label: t("pathways.back") }} />
      <ErrorNote message={error} />
      {data ? <OwnReadinessView r={data} /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </div>
  );
}
