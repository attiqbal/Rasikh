"use client";

import { use, useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { ApiError, get, type LessonSummary } from "@/lib/api";
import { Card, ErrorNote } from "@/components/ui";

// The lesson list. Each lesson is short and ends with a real practice question.
export default function Lessons({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [list, setList] = useState<LessonSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<{ lessons: LessonSummary[] }>(`/students/${id}/lessons`)
      .then((r) => setList(r.lessons))
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load lessons."));
  }, [id]);

  if (error && !list) return <ErrorNote message={error} />;
  if (!list) return <p>Loading…</p>;
  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Lessons</h1>
      {list.length === 0 && (
        <p>Lessons are being reviewed and will appear here once approved. Practice and flashcards are ready now.</p>
      )}
      <ul className="flex flex-col gap-3">
        {list.map((l) => (
          <li key={l.lesson_id}>
            <a href={`/app/s/${id}/lessons/${l.lesson_id}`} className="block">
              <Card className="flex flex-col gap-1">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-display text-2xl leading-[0.95]">{l.title}</h2>
                  {l.completed && <CheckCircle2 aria-label="Completed" className="shrink-0 text-success" />}
                </div>
                <p className="text-sm text-muted-foreground">{l.summary}</p>
                <p className="text-sm font-semibold">
                  {l.minutes} min{l.unreviewed ? " · Draft, private testing only" : ""}
                  {!l.completed && l.furthest_block > 0 ? " · In progress" : ""}
                </p>
              </Card>
            </a>
          </li>
        ))}
      </ul>
      <a href={`/app/s/${id}`} className="font-semibold text-primary underline">Back</a>
    </div>
  );
}
