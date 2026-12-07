"use client";

import { useEffect, useState } from "react";
import { ApiError, put } from "@/lib/api";
import { examName } from "@/lib/catalogue";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { SITE_NAME } from "@/lib/site";

// "How did your exam go?" Opened from the feedback email. Answering is optional and only helps us
// check whether practice matches real results; it never changes scores or access (invariant 1).

type Outcome = "passed" | "not_passed" | "declined";
// Labels: results.choice.*
const CHOICES: { value: Outcome; key: string }[] = [
  { value: "passed", key: "passed" },
  { value: "not_passed", key: "notPassed" },
  { value: "declined", key: "declined" },
];

export default function Results() {
  const { me } = useMe();
  const t = useT();
  const [exam, setExam] = useState("sat");
  const students = me.students.filter((s) => s.consents.guardian_consent && s.exams.includes(exam));
  const [done, setDone] = useState<Record<string, Outcome>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const e = new URLSearchParams(window.location.search).get("exam");
    if (e && /^[a-z0-9-]{1,16}$/.test(e)) setExam(e);
  }, []);

  async function answer(studentId: string, outcome: Outcome) {
    setError(null);
    try {
      await put(`/students/${studentId}/enrolments/${exam}/outcome`, { outcome });
      setDone((d) => ({ ...d, [studentId]: outcome }));
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 404
          ? t("results.notCourse", { exam: examName(exam) })
          : t("results.saveFailed"),
      );
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={examName(exam)} title={t("results.title")}>
        {t("results.intro", { exam: examName(exam), name: SITE_NAME })}
      </PageTitle>
      <ErrorNote message={error} />
      {students.length === 0 && (
        <Card>{t("results.noStudent", { exam: examName(exam) })}</Card>
      )}
      {students.map((s) => (
        <Card key={s.id} className="flex flex-col gap-3">
          <h2 className="font-display text-3xl leading-[0.9]">{s.nickname}</h2>
          {done[s.id] ? (
            <p className="text-muted-foreground">{t("results.thanks")}</p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            {CHOICES.map((c) => (
              <Button key={c.value} onClick={() => void answer(s.id, c.value)}
                variant={done[s.id] === c.value ? "primary" : "ghost"}>
                {t(`results.choice.${c.key}`)}
              </Button>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}
