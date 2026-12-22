"use client";

// The school's lesson studio (Rasikh 2031 B2): every lesson the teacher can see, and a new one.

import { use } from "react";
import Link from "next/link";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { LessonList } from "@/components/lesson-studio";

export default function LessonStudio({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  useTabTitle(t("b2.studio.title"));
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b2.studio.title")}</h1>
        <Link href={`/app/school/library/${org}`} className="inline-flex min-h-11 items-center underline">{t("b2.library.title")}</Link>
      </div>
      <LessonList org={org} />
    </div>
  );
}
