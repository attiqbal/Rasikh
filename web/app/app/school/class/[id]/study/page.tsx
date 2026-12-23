"use client";

// The class's study notebooks (study space), for its teachers and the school's leaders.

import { use } from "react";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { ClassNotebooks } from "@/components/study-space";

export default function ClassStudyPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  useTabTitle(t("notebook.listTitle"));
  return (
    <>
      <h1 className="sr-only">{t("notebook.listTitle")}</h1>
      <ClassNotebooks classId={id} canCreate />
    </>
  );
}
