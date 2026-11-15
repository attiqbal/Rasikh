"use client";

import { use } from "react";
import { watchHref, type SubjectView } from "@/lib/learning-path";
import { Meter, useLearnData, useUnitCheck } from "@/components/learn-tracker";
import { ContinueCard, LinkRow, UnitCard, VideoShelf } from "@/components/path-cards";
import { ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";

// The Learn hub: concepts only. Each subject's units in teaching order (foundation videos, then
// lessons, then a unit check). How the test itself works lives on the Mock tab; building speed
// lives on Practice. The page is the path itself, so it has no side tracker (lessons and videos do).
export default function Lessons({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { lessons, view, error } = useLearnData(id);
  const check = useUnitCheck(id);
  const course = useCourse();

  if (error && !lessons) return <ErrorNote message={error} />;
  if (!lessons) return <p>Loading…</p>;
  const units = view.subjects.flatMap((s) => s.units);
  const done = units.reduce((n, u) => n + u.done, 0);
  const total = units.reduce((n, u) => n + u.total, 0);
  const next = view.next;
  return (
    <div className="flex flex-col gap-8">
      <PageTitle title="Learn" eyebrow={course.enrolled.length > 1 || !course.isSat ? course.name : undefined}>
        {course.isSat
          ? "Every topic in the order that builds a strong base, with a short check after each unit."
          : `Every ${course.short} skill, section by section, each with a step-by-step lesson and practice.`}{" "}
        {done} of {total} steps done.
      </PageTitle>

      {next && <ContinueCard step={next} unit={units.find((u) => u.steps.includes(next))} />}

      <ErrorNote message={check.error} />
      {view.subjects.map((s) => (
        <Subject key={s.id} subject={s} nextKey={next?.key} checking={check.busy} onCheck={check.start} />
      ))}

      {course.isSat && <section aria-labelledby="library" className="flex flex-col gap-3">
        <h2 id="library" className="font-display text-3xl">Traps</h2>
        <LinkRow href="/app/traps" name="Trap guide" blurb="Every kind of wrong answer the test sets, and how to see it coming." />
        <VideoShelf
          name="Trap shorts"
          blurb="75-second films on the tricky answers that catch people, one per trap."
          videos={lessons.library?.trap ?? []}
          href={(l) => watchHref(id, l)}
        />
      </section>}
    </div>
  );
}

function Subject({ subject, nextKey, checking, onCheck }: { subject: SubjectView; nextKey?: string; checking: string | null; onCheck: (unitId: string) => void }) {
  return (
    <section aria-labelledby={`subject-${subject.id}`} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <div className="flex items-baseline justify-between gap-3">
          <h2 id={`subject-${subject.id}`} className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">{subject.name}</h2>
          <span className="text-sm font-semibold tabular-nums text-heading">{subject.done}/{subject.total}</span>
        </div>
        <p className="text-sm text-muted-foreground">{subject.goal}</p>
        <Meter value={subject.done} max={subject.total} label={`${subject.name} progress`} />
      </div>
      <ol className="flex flex-col gap-4">
        {subject.units.map((u, i) => (
          <li key={u.id}>
            <UnitCard
              unit={u}
              number={i + 1}
              // Open the unit being worked on; finished and later units fold to their header.
              open={u.steps.some((st) => st.key === nextKey) || (u.done > 0 && u.done < u.total)}
              checking={checking === u.id}
              onCheck={() => onCheck(u.id)}
            />
          </li>
        ))}
      </ol>
    </section>
  );
}

