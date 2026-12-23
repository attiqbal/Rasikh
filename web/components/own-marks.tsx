"use client";

// A child's released marks in one class, for the pupil or a linked parent (Rasikh B3). Only their
// own marks: no class average, no position. The school decides whether they show; when it does not,
// the server answers "not found" and nothing appears here.

import { useEffect, useState } from "react";
import { Card } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { useSubjectName } from "@/components/subject-picker";
import { b3Api, type OwnMark } from "@/lib/assignments";

export function OwnMarks({ classId, pupil }: { classId: string; pupil?: string }) {
  const t = useT();
  const subjectName = useSubjectName();
  const [marks, setMarks] = useState<OwnMark[] | null>(null);
  useEffect(() => { (pupil ? b3Api.childMarks(classId, pupil) : b3Api.myMarks(classId)).then(setMarks, () => setMarks(null)); }, [classId, pupil]);
  if (!marks || marks.length === 0) return null;
  return (
    <Card>
      <h3 className="mb-2 font-semibold text-heading">{t(pupil ? "b3.marks.child" : "b3.marks.mine")}</h3>
      <ul className="flex flex-col gap-1">
        {marks.map((m) => (
          <li key={m.assignment_id} className="flex flex-wrap items-baseline justify-between gap-2">
            <span>{m.title} <span className="text-sm text-muted-foreground">· {subjectName(m.subject)}</span></span>
            <span>{m.status === "marked" ? t("b3.marks.outOf", { points: m.points ?? 0, max: m.max_points ?? 0 }) : t(`b3.grades.${m.status}`)}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
