"use client";

// A leader's view of every conversation between home and school (B5). Topics only; opening one
// is recorded. A school can switch this off (comms.leaders_see_threads).

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { ThreadList } from "@/components/families/threads";
import { useT } from "@/components/i18n-provider";
import { threadsApi } from "@/lib/family";
import { useLoad } from "@/lib/use-load";

export default function SchoolThreads({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, error } = useLoad(() => threadsApi.school(org), [org]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.threads.schoolTitle")} intro={t("b5.threads.schoolIntro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <ErrorNote message={error} />
      {data ? <ThreadList threads={data} leader /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </div>
  );
}
