"use client";

// The prompt studio for one class (AI lab, B11). Pupils see their own tries; the class's
// teachers can also run it on the class screen and see what their pupils tried.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { PromptStudio, PupilPromptRuns } from "@/components/ai-lab/prompt-studio";
import { schoolsApi } from "@/lib/schools";

export default function PromptStudioPage({ params }: { params: Promise<{ cls: string }> }) {
  const { cls } = use(params);
  const t = useT();
  useTabTitle(t("b11.prompts.title"));
  const [names, setNames] = useState<Map<string, string> | null>(null);
  useEffect(() => {
    // Only staff can read the class roster; for a pupil this is a 404 and the pupils' tries stay hidden.
    schoolsApi.klass(cls).then((k) => setNames(new Map(k.pupils.map((p) => [p.id, p.display_name]))), () => setNames(null));
  }, [cls]);
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/ai-lab" className="w-fit text-sm underline">{t("b11.prompts.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("b11.prompts.title")}</h1>
      <PromptStudio classId={cls} />
      {names && <PupilPromptRuns classId={cls} names={names} />}
    </div>
  );
}
