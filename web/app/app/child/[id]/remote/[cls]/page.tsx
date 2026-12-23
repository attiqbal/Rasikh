"use client";

import { use } from "react";
import Link from "next/link";
import { RemoteDay } from "@/components/remote-day";
import { useT } from "@/components/i18n-provider";

export default function ChildRemote({ params }: { params: Promise<{ id: string; cls: string }> }) {
  const { id, cls } = use(params);
  const t = useT();
  return (
    <div className="flex flex-col gap-4">
      <Link href={`/app/child/${id}`} className="inline-flex min-h-11 w-fit items-center text-sm underline">{t("rasikh.parent.backToChild")}</Link>
      <RemoteDay cls={cls} pupil={id} />
    </div>
  );
}
