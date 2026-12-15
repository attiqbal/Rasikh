"use client";

// A parent's view of their child's week (Rasikh 2031 B1). The server checks the parent link.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { TimetableWeek } from "@/components/timetable-week";
import { schoolYear } from "@/lib/schools";
import { timetableApi, type Week } from "@/lib/timetable";

export default function ChildWeek({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [week, setWeek] = useState<(Week & { display_name: string }) | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(week ? t("b1.child.title", { name: week.display_name }) : null);
  useEffect(() => { timetableApi.child(id, schoolYear()).then(setWeek, () => setError(t("rasikh.notFound"))); }, [id, t]);
  if (error) return <ErrorNote message={error} />;
  if (!week) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/child/${id}`} className="w-fit text-sm underline">{t("rasikh.parent.back")}</Link>
      <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{t("b1.child.title", { name: week.display_name })}</h1>
      <Surface className="p-6"><TimetableWeek week={week} caption={t("b1.child.title", { name: week.display_name })} show="subject" /></Surface>
    </div>
  );
}
