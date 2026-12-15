"use client";

// My week (Rasikh 2031 B1): a teacher's own lessons, or a pupil's classes. Pupils see teacher
// names only where their school chose to show them.

import { useEffect, useState } from "react";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { TimetableWeek } from "@/components/timetable-week";
import { schoolYear } from "@/lib/schools";
import { timetableApi, type Week } from "@/lib/timetable";

export default function MyWeek() {
  const t = useT();
  const [week, setWeek] = useState<(Week & { role: "teacher" | "pupil" }) | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(t("b1.me.title"));
  useEffect(() => { timetableApi.me(schoolYear()).then(setWeek, () => setError(t("b1.me.none"))); }, [t]);
  if (error) return <ErrorNote message={error} />;
  if (!week) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b1.me.title")}</h1>
      <Surface className="p-6">
        <TimetableWeek week={week} caption={t("b1.me.title")} show={week.role === "teacher" ? "both" : "subject"} />
      </Surface>
    </div>
  );
}
