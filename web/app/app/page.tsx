"use client";

import { useState } from "react";
import { ApiError, newKey, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { StreakChip, useProgress } from "@/components/streak";
import { Button, Card, ErrorNote, Field } from "@/components/ui";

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
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Your students</h1>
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
