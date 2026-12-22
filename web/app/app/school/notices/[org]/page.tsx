"use client";

// School notices for staff (B5): write one in Arabic, English or both, see how many families
// opened it, and withdraw it. Leaders write to the whole school, teachers to their own classes.

import { use, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, useWhen } from "@/components/ui/page";
import { NoticeForm } from "@/components/families/notices";
import { useLocale, useT } from "@/components/i18n-provider";
import { noticesApi, noticeText, type Notice } from "@/lib/family";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function SchoolNotices({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, error, reload, act } = useLoad(async () => {
    const [notices, school, classes] = await Promise.all([noticesApi.school(org), schoolsApi.school(org), schoolsApi.classes(org)]);
    return { notices, classes: classes.classes, leads: school.my_roles.some((r) => r === "school_admin" || r === "school_leader") };
  }, [org]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.notices.title")} intro={t("b5.notices.intro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {(data.leads || data.classes.length > 0) && <NoticeForm org={org} classes={data.classes} leads={data.leads} onDone={reload} />}
          <h2 className="text-xl font-semibold text-heading">{t("b5.notices.sent")}</h2>
          {data.notices.length === 0 && <p className="text-muted-foreground">{t("b5.notices.none")}</p>}
          <ul className="flex flex-col gap-3">
            {data.notices.map((n) => <li key={n.id}><StaffNotice n={n} act={act} where={data.classes.find((c) => c.id === n.class_id)?.name ?? t("b5.notices.wholeSchool")} /></li>)}
          </ul>
        </>
      )}
    </div>
  );
}

function StaffNotice({ n, where, act }: { n: Notice; where: string; act: (a: () => Promise<unknown>) => Promise<boolean> }) {
  const t = useT();
  const locale = useLocale();
  const when = useWhen();
  const text = noticeText(n, locale);
  const [reach, setReach] = useState<Awaited<ReturnType<typeof noticesApi.reach>> | null>(null);
  return (
    <Card>
      <h3 lang={text.lang} dir="auto" className="text-lg font-semibold text-heading">{text.title}</h3>
      <p className="mt-1 text-sm text-muted-foreground">{[when(n.published_at), where, t(`b5.audience.${n.audience}`)].join(" · ")}</p>
      <p lang={text.lang} dir="auto" className="mt-3 whitespace-pre-line">{text.body}</p>
      {n.can_manage && (
        <div className="mt-3 flex flex-wrap items-center gap-3">
          {reach ? (
            <p role="status" className="text-sm">
              {reach.parents_expected === null ? t("b5.notices.readCount", { read: reach.read }) : t("b5.notices.reach", { read: reach.read, all: reach.parents_expected })}
              {reach.acknowledged !== null && ` ${t("b5.notices.reachAck", { n: reach.acknowledged })}`}
            </p>
          ) : <Btn tone="outline" onClick={() => act(async () => setReach(await noticesApi.reach(n.id)))}>{t("b5.notices.whoRead")}</Btn>}
          <Btn tone="danger" onClick={() => act(() => noticesApi.withdraw(n.id))}>{t("b5.notices.withdraw")}</Btn>
        </div>
      )}
    </Card>
  );
}
