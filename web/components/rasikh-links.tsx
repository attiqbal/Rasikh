"use client";

// Account-menu links to Rasikh's learning screens: a pupil's own page, and each linked child's
// page for a parent. Shown only when /schools/me says the person is a pupil or a linked parent.

import { useEffect, useState } from "react";
import { useT } from "@/components/i18n-provider";
import { notificationsApi } from "@/lib/family";
import { useSchoolMe } from "@/lib/school-me";
import { usesSchool } from "@/lib/school-nav";

export function RasikhLinks() {
  const t = useT();
  const me = useSchoolMe();
  const [unread, setUnread] = useState(0);
  const inSchool = usesSchool(me);
  useEffect(() => {
    if (inSchool) notificationsApi.list().then((n) => setUnread(n.unread), () => setUnread(0));
  }, [inSchool]);
  if (!me) return null;
  return (
    <>
      {inSchool && (
        <li>
          <a href="/app/notifications" className="flex min-h-11 items-center justify-between rounded-full px-4 hover:bg-[#333]">
            {t("b5.notifications.title")}
            {unread > 0 && <span className="rounded-full bg-primary px-2 text-sm text-primary-foreground">{unread}</span>}
          </a>
        </li>
      )}
      {inSchool && !me.pupil && (
        <li>
          <a href="/app/messages" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("b5.threads.title")}</a>
        </li>
      )}
      {me.pupil && (
        <li>
          <a href="/app/pupil" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("rasikh.nav.myLearning")}</a>
        </li>
      )}
      {me.children.map((c) => (
        <li key={c.id}>
          <a href={`/app/child/${c.id}`} className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("rasikh.nav.child", { name: c.display_name })}</a>
        </li>
      ))}
    </>
  );
}
