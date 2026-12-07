"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowRight } from "lucide-react";
import type { Video } from "@/lib/api";
import { examOfLabel, findStep, stepAfter, watchHref, type Area } from "@/lib/learning-path";
import { GuideFrame, LearnFrame, useLearnData } from "@/components/learn-tracker";
import { VideoStage } from "@/components/video";
import { useTutorPage } from "@/components/tutor-dock";
import { Crumbs } from "@/components/app-nav";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// Names of the library groups: watch.group.* (testDay, basics, trap, app, promo, start).
const GROUP_KEY: Record<string, string> = { test_day: "testDay", basics: "basics", trap: "trap", app: "app", promo: "promo", start: "start" };

// Watch a video that is not part of one lesson. On Learn: a unit's basics videos and trap
// shorts. On Mock: the exam-guide videos (how the digital SAT works, test-day skills) and the app
// guides. The playlist is the unit (or library group) the video belongs to.
export function WatchView({ id, label, area }: { id: string; label: string; area: Area }) {
  const { lessons, view, error, markVideo } = useLearnData(id, examOfLabel(label));
  const t = useT();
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
  const group = GROUP_KEY[all.get(current)?.group ?? ""];
  const heading = place ? place.unit.title : group ? t(`watch.group.${group}`) : t("path.videos");
  useTabTitle(all.get(current)?.title ?? heading);

  // Exam-guide videos belong to the Mock tab: old Learn links move there.
  useEffect(() => {
    if (area === "learn" && place?.area === "mock") window.location.replace(watchHref(id, current, "mock"));
  }, [area, place?.area, id, current]);

  useEffect(() => {
    if (current !== label) window.history.replaceState(null, "", watchHref(id, current, area));
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [current, label, id, area]);

  if (error && !lessons) return <ErrorNote message={error} />;
  if (!lessons) return <p>{t("common.loading")}</p>;
  if (!playlist.length) return <ErrorNote message={t("watch.notFound")} />;
  const lastKey = playlist[playlist.length - 1]?.label;
  const after = place && lastKey ? stepAfter(view, lastKey) : null;
  const content = (
      <div className="flex flex-col gap-4">
        <h1 className="sr-only">{all.get(current)?.title ?? heading}</h1>
        <Crumbs trail={[area === "mock" ? { label: t("nav.mock"), href: `/app/s/${id}/mock` } : { label: t("nav.learn"), href: `/app/s/${id}/lessons` }, { label: heading }]} />
        <VideoStage
          studentId={id}
          playlist={playlist}
          current={current}
          onSelect={setCurrent}
          heading={heading}
          onWatched={(v) => {
            setSeen((s) => ({ ...s, [v.label]: v }));
            markVideo(v);
          }}
          after={after && (
            <a href={after.href} className="flex min-h-16 items-center gap-3 rounded-[var(--radius-lg)] bg-primary px-5 py-3 text-primary-foreground">
              <span className="flex-1">
                <span className="block text-xs font-semibold uppercase tracking-wide">{area === "mock" ? t("path.upNext") : t("watch.upNextTopics")}</span>
                <span className="block font-display text-xl">{after.kind === "lesson" ? t("watch.lessonTitle", { title: after.title }) : after.title}</span>
              </span>
              <ArrowRight aria-hidden className="size-6" />
            </a>
          )}
        />
      </div>
  );
  return area === "mock"
    ? <GuideFrame current={current} view={view}>{content}</GuideFrame>
    : <LearnFrame studentId={id} current={current} view={view}>{content}</LearnFrame>;
}
