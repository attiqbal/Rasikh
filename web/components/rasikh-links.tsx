"use client";

// Account-menu links to Rasikh's learning screens: a pupil's own page, and each linked child's
// page for a parent. Shown only when /schools/me says the person is a pupil or a linked parent.

import { useEffect, useState } from "react";
import { useT } from "@/components/i18n-provider";
import { schoolsApi, type SchoolsMe } from "@/lib/schools";

export function RasikhLinks() {
  const t = useT();
  const [me, setMe] = useState<SchoolsMe | null>(null);
  useEffect(() => { schoolsApi.me().then(setMe, () => setMe(null)); }, []);
  if (!me) return null;
  return (
    <>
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
