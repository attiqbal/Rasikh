"use client";

import { use, useEffect, useMemo, useState } from "react";
import { ArrowRight } from "lucide-react";
import type { Video } from "@/lib/api";
import { findStep, stepAfter } from "@/lib/learning-path";
import { LearnFrame, useLearnData } from "@/components/learn-tracker";
import { VideoStage } from "@/components/video";
import { useTutorPage } from "@/components/tutor-dock";
import { Crumbs } from "@/components/app-nav";
import { ErrorNote } from "@/components/ui";

const GROUP_NAME: Record<string, string> = {
  test_day: "Test-day skills", basics: "Basics", trap: "Trap shorts", app: "How to use Examutor", promo: "About Examutor",
};

// Watch a video that is not part of one lesson: the Start here videos, a unit's basics videos,
// test-day skills and the library. The playlist is the unit (or library group) it belongs to.
export default function Watch({ params }: { params: Promise<{ id: string; label: string }> }) {
  const { id, label } = use(params);
  const { lessons, view, error } = useLearnData(id);
  const [current, setCurrent] = useState(label);
  const [seen, setSeen] = useState<Record<string, Video>>({});

  const all = useMemo(() => {
    const m = new Map<string, Video>();
    for (const v of lessons?.orientation ?? []) m.set(v.label, v);
    for (const [g, list] of Object.entries(lessons?.library ?? {})) for (const v of list) m.set(v.label, { ...v, group: v.group ?? g });
    for (const v of Object.values(seen)) m.set(v.label, v);
    return m;
  }, [lessons, seen]);

  const place = findStep(view, current);
  const playlist: Video[] = useMemo(() => {
    if (place) return place.unit.steps.filter((s) => s.kind === "video").map((s) => all.get(s.key)).filter((v): v is Video => !!v);
    const v = all.get(current);
    if (!v) return [];
    return [...all.values()].filter((x) => x.group === v.group && !x.skill_id);
  }, [place, all, current]);
  const askLesson = place?.unit.steps.find((s) => s.kind === "lesson");
  useTutorPage(askLesson && askLesson.kind === "lesson" ? { studentId: id, lessonId: askLesson.lessonId } : null);
  const heading = place ? place.unit.title : GROUP_NAME[all.get(current)?.group ?? ""] ?? "Videos";

  useEffect(() => {
    if (current !== label) window.history.replaceState(null, "", `/app/s/${id}/watch/${current}`);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [current, label, id]);

  if (error && !lessons) return <ErrorNote message={error} />;
  if (!lessons) return <p>Loading…</p>;
  if (!playlist.length) return <ErrorNote message="That video was not found." />;
  const lastKey = playlist[playlist.length - 1]?.label;
  const after = place && lastKey ? stepAfter(view, lastKey) : null;
  return (
    <LearnFrame studentId={id} current={current} view={view}>
      <div className="flex flex-col gap-4">
        <Crumbs trail={[{ label: "Learn", href: `/app/s/${id}/lessons` }, { label: heading }]} />
        <VideoStage
          studentId={id}
          playlist={playlist}
          current={current}
          onSelect={setCurrent}
          heading={heading}
          onWatched={(v) => setSeen((s) => ({ ...s, [v.label]: v }))}
          after={after && (
            <a href={after.href} className="flex min-h-16 items-center gap-3 rounded-[var(--radius-lg)] bg-primary px-5 py-3 text-primary-foreground">
              <span className="flex-1">
                <span className="block text-xs font-semibold uppercase tracking-wide">Up next in your path</span>
                <span className="block font-display text-xl">{after.kind === "lesson" ? `Lesson: ${after.title}` : after.title}</span>
              </span>
              <ArrowRight aria-hidden className="size-6" />
            </a>
          )}
        />
      </div>
    </LearnFrame>
  );
}
