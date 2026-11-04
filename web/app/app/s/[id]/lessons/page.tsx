"use client";

import { use, useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { ApiError, get, type LessonList, type LessonListItem } from "@/lib/api";
import { Card, ErrorNote } from "@/components/ui";
import { VideoCard } from "@/components/video";

const SECTIONS = [
  { key: "reading_writing", name: "Reading and Writing" },
  { key: "math", name: "Math" },
] as const;

// The Learn hub: getting-started videos, then one lesson per skill, grouped by section. Each
// lesson has its videos, a practice set per video and every bank question for its skill.
export default function Lessons({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [data, setData] = useState<LessonList | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<LessonList>(`/students/${id}/lessons`)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load lessons."));
  }, [id]);

  if (error && !data) return <ErrorNote message={error} />;
  if (!data) return <p>Loading…</p>;
  const list = data.lessons;
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Learn</h1>
      {data.orientation.length > 0 && (
        <details className="group flex flex-col gap-3">
          <summary className="cursor-pointer font-display text-2xl font-light">
            Getting started ({data.orientation.length} short videos)
          </summary>
          <div className="mt-3 flex flex-col gap-3">
            {data.orientation.map((v) => <VideoCard key={v.label} video={v} studentId={id} />)}
          </div>
        </details>
      )}
      {list.length === 0 && (
        <p>Lessons are being reviewed and will appear here once approved. Practice and flashcards are ready now.</p>
      )}
      {SECTIONS.map((sec) => {
        const rows = list.filter((l) => l.section === sec.key);
        if (rows.length === 0) return null;
        return (
          <section key={sec.key} aria-label={sec.name} className="flex flex-col gap-3">
            <h2 className="font-display text-2xl font-light">{sec.name}</h2>
            <ul className="flex flex-col gap-3">
              {rows.map((l) => <LessonRow key={l.lesson_id} l={l} id={id} />)}
            </ul>
          </section>
        );
      })}
      <a href={`/app/s/${id}/traps`} className="font-semibold text-primary underline">Traps and pitfalls</a>
      <a href={`/app/s/${id}`} className="font-semibold text-primary underline">Back</a>
    </div>
  );
}

function LessonRow({ l, id }: { l: LessonListItem; id: string }) {
  const videoNote = l.videos === 0 ? null
    : l.videos_ready === l.videos ? `${l.videos} videos`
    : l.videos_ready > 0 ? `${l.videos_ready} of ${l.videos} videos ready`
    : `${l.videos} videos coming`;
  return (
    <li>
      <a href={`/app/s/${id}/lessons/${l.lesson_id}`} className="block">
        <Card className="flex flex-col gap-1">
          <div className="flex items-center justify-between gap-2">
            <h3 className="font-display text-2xl leading-[0.95]">{l.title}</h3>
            {l.completed && <CheckCircle2 aria-label="Completed" className="shrink-0 text-success" />}
          </div>
          <p className="text-sm text-muted-foreground">{l.summary}</p>
          <p className="text-sm font-semibold">
            {l.minutes} min read
            {videoNote ? ` · ${videoNote}` : ""}
            {` · ${l.questions} practice questions`}
            {l.unreviewed ? " · Draft, private testing only" : ""}
            {!l.completed && l.furthest_block > 0 ? " · In progress" : ""}
          </p>
        </Card>
      </a>
    </li>
  );
}
