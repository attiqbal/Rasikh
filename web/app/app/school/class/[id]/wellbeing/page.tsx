"use client";
// One class's wellbeing check-in, for its teachers and the welfare team only.
import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { CheckInList } from "@/components/wellbeing-checkin";
import { checkinApi } from "@/lib/checkin";
import { useLoad } from "@/lib/use-load";

export default function ClassCheckIn({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => checkinApi.forClass(id), [id]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("checkin.staff.title")} intro={t("checkin.staff.intro")} />
      <ErrorNote message={error} />
      {data ? <CheckInList data={data} showClass={false} onFollowedUp={(c) => void act(() => checkinApi.followedUp(c))} /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </div>
  );
}
