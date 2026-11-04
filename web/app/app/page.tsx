"use client";

import { useState } from "react";
import { ApiError, newKey, post, put, type Student } from "@/lib/api";
import { useMe } from "@/lib/session";
import { StreakChip, useProgress } from "@/components/streak";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";

function StudentStreak({ id }: { id: string }) {
  const p = useProgress(id);
  return p ? <StreakChip n={p.streak.current} /> : null;
}

export default function Dashboard() {
  const { me, reload } = useMe();
  const [adding, setAdding] = useState(me.students.length === 0);
  const [nickname, setNickname] = useState("");
  const [band, setBand] = useState("16-17");
  const [timing, setTiming] = useState("standard");
  const [error, setError] = useState<string | null>(null);
  const [key] = useState(() => newKey("student"));

  async function addStudent(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await post("/students", { nickname, age_band: band, timing_profile: timing }, key);
      setAdding(false);
      await reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add the student.");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow="Account" title="Students and settings">
        Open a student to see their day, or change what they can use.
      </PageTitle>
      {me.students.map((s) => (
        <Card key={s.id}>
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl leading-[0.95]">{s.nickname}</h2>
              <p className="mb-1 text-sm text-muted-foreground">Age {s.age_band}</p>
              {s.consents.guardian_consent && <StudentStreak id={s.id} />}
            </div>
            {s.consents.guardian_consent ? (
              <a href={`/app/s/${s.id}`} className="inline-flex min-h-11 items-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
                Open
              </a>
            ) : (
              <span className="rounded-full bg-accent px-3 py-1 text-sm font-semibold text-accent-foreground">
                Waiting for your consent email
              </span>
            )}
          </div>
          {s.consents.guardian_consent && <TutorSetting student={s} onChange={reload} />}
        </Card>
      ))}
      {adding ? (
        <Card>
          <form onSubmit={addStudent} className="flex flex-col gap-4">
            <h2 className="font-display text-2xl leading-[0.95]">Add a student</h2>
            <p className="text-sm text-muted-foreground">
              We email you a link to confirm consent. We ask for an age range only, never a birth
              date.
            </p>
            <Field label="Nickname" required maxLength={40} value={nickname} onChange={(e) => setNickname(e.target.value)} />
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Age</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={band} onChange={(e) => setBand(e.target.value)}>
                <option value="13-15">13 to 15</option>
                <option value="16-17">16 to 17</option>
                <option value="18+">18 or older</option>
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Practice timing</span>
              <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={timing} onChange={(e) => setTiming(e.target.value)}>
                <option value="standard">Standard time</option>
                <option value="time_and_half">Time and a half</option>
                <option value="double_time">Double time</option>
              </select>
              <span className="mt-1 block text-sm text-muted-foreground">
                A practice setting you choose. It is not an approved accommodation.
              </span>
            </label>
            <ErrorNote message={error} />
            <Button>Add student</Button>
          </form>
        </Card>
      ) : (
        <Button variant="ghost" onClick={() => setAdding(true)}>
          Add another student
        </Button>
      )}
    </div>
  );
}

/** The AI tutor is a separate guardian choice (moved here from the student's home page). */
function TutorSetting({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  async function toggle(granted: boolean) {
    setError(null);
    try {
      await put(`/students/${student.id}/consents/ai_tutor`, { granted });
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change that setting.");
    }
  }
  return (
    <div className="mt-5 flex flex-col gap-2 border-t border-hairline pt-4">
      <h3 className="font-semibold text-heading">AI tutor</h3>
      <p className="text-sm text-muted-foreground">
        A separate choice for the parent or guardian. When on, {student.nickname} can ask for hints and explanations
        on practice questions and in lessons. It is never available during a mock exam, and it is part of a paid add-on.
      </p>
      <label className="flex min-h-11 items-center gap-3">
        <input type="checkbox" className="size-5" checked={student.consents.ai_tutor} onChange={(e) => toggle(e.target.checked)} />
        <span>Allow the AI tutor for {student.nickname}</span>
      </label>
      <ErrorNote message={error} />
    </div>
  );
}
