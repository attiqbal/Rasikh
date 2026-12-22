"use client";

// Letter practice for young pupils (KG to Grade 3 by default; a school setting). Theirs alone,
// with on-device guidance; their teacher can see the latest try of each letter.

import { use } from "react";
import Link from "next/link";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { LetterPractice } from "@/components/letters";

export default function MyLetters({ params }: { params: Promise<{ cls: string }> }) {
  const { cls } = use(params);
  const t = useT();
  useTabTitle(t("b2.letters.title"));
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/pupil" className="w-fit text-sm underline">{t("pathways.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("b2.letters.title")}</h1>
      <LetterPractice classId={cls} />
    </div>
  );
}
