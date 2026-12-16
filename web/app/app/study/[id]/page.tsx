"use client";

// One study notebook. The server decides whether the reader is the class's staff (build, share,
// study tools) or a pupil (read, ask, study what was shared).

import { use } from "react";
import { useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { NotebookScreen } from "@/components/study-space";

export default function NotebookPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  useTabTitle(t("notebook.listTitle"));
  return <NotebookScreen id={id} />;
}
