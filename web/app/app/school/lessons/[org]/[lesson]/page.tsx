"use client";

// One lesson in the studio (Rasikh 2031 B2): edit the draft, publish, versions, copy.

import { use } from "react";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { LessonEditor } from "@/components/lesson-studio";

export default function LessonPage({ params }: { params: Promise<{ org: string; lesson: string }> }) {
  const { org, lesson } = use(params);
  const t = useT();
  useTabTitle(t("b2.studio.title"));
  return <LessonEditor org={org} lessonId={lesson} />;
}
