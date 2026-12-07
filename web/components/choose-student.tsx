"use client";

import { useEffect, type ReactNode } from "react";
import { useMe } from "@/lib/session";
import { useCurrentStudent } from "@/lib/current-student";
import { Card } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// Tab landing pages without a student in the address: go straight to the current student's
// page (or `to` under it, such as "/lessons"), otherwise pick one.
export function ChooseStudent({ title, to = "", children }: { title: string; to?: string; children?: ReactNode }) {
  const { me } = useMe();
  const t = useT();
  const current = useCurrentStudent();
  const ready = me.students.filter((s) => s.consents.guardian_consent);
  useEffect(() => {
    if (current) window.location.replace(`/app/s/${current.id}${to}`);
  }, [current, to]);
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {ready.length === 0 && (
        <p>
          {t("choose.empty")}{" "}
          <a href="/app" className="font-semibold text-primary underline">{t("choose.account")}</a>
        </p>
      )}
      {ready.map((s) => (
        <Card key={s.id}>
          <a href={`/app/s/${s.id}${to}`} className="font-display text-2xl leading-[0.95] underline">{s.nickname}</a>
        </Card>
      ))}
      {children}
    </div>
  );
}
