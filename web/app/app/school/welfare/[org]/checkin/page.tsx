"use client";
// The whole school's wellbeing check-in, for the welfare team only.
import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { CheckInList } from "@/components/wellbeing-checkin";
import { checkinApi } from "@/lib/checkin";
import { useLoad } from "@/lib/use-load";

export default function SchoolCheckIn({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => checkinApi.forSchool(org), [org]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("checkin.staff.title")} intro={t("checkin.staff.intro")} back={{ href: `/app/school/welfare/${org}`, label: t("rasikh.welfare.title") }} />
      <ErrorNote message={error} />
      {data ? <CheckInList data={data} showClass onFollowedUp={(c) => void act(() => checkinApi.followedUp(c))} /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </div>
  );
}
