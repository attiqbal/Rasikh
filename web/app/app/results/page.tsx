"use client";

import { useEffect, useState } from "react";
import { ApiError, put } from "@/lib/api";
import { examName } from "@/lib/catalogue";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";

// "How did your exam go?" Opened from the feedback email. Answering is optional and only helps us
// check whether practice matches real results; it never changes scores or access (invariant 1).

type Outcome = "passed" | "not_passed" | "declined";
const CHOICES: { value: Outcome; label: string }[] = [
  { value: "passed", label: "I passed" },
  { value: "not_passed", label: "I did not pass" },
  { value: "declined", label: "Prefer not to say" },
];

export default function Results() {
  const { me } = useMe();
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
          ? `${examName(exam)} is not one of this student's courses, so there is nothing to answer for it.`
          : "We could not save that. Please try again.",
      );
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={examName(exam)} title="How did it go?">
        The {examName(exam)} exam: one tap, optional. It helps us check whether Examutor practice
        matches real results. It is never shown to anyone else and does not change your practice scores.
      </PageTitle>
      <ErrorNote message={error} />
      {students.length === 0 && (
        <Card>There is no student on this account studying for {examName(exam)}, so there is nothing to answer.</Card>
      )}
      {students.map((s) => (
        <Card key={s.id} className="flex flex-col gap-3">
          <h2 className="font-display text-3xl leading-[0.9]">{s.nickname}</h2>
          {done[s.id] ? (
            <p className="text-muted-foreground">Thank you. You can change your answer below.</p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            {CHOICES.map((c) => (
              <Button key={c.value} onClick={() => void answer(s.id, c.value)}
                variant={done[s.id] === c.value ? "primary" : "ghost"}>
                {c.label}
              </Button>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}
