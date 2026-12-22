"use client";

// One conversation between a parent and a member of staff (B5). Opening it marks it read.

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { Conversation } from "@/components/families/threads";
import { useT } from "@/components/i18n-provider";
import { threadsApi } from "@/lib/family";
import { useLoad } from "@/lib/use-load";

export default function ThreadPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => threadsApi.open(id), [id]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={data?.topic ?? t("b5.threads.title")} back={{ href: "/app/messages", label: t("b5.threads.back") }} />
      <ErrorNote message={error} />
      {data ? <Conversation thread={data} act={act} /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </div>
  );
}
