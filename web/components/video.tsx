"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { SPEEDS, readSpeed, saveSpeed } from "@/lib/video-speed";
import { Captions, CheckCircle2, ChevronLeft, ChevronRight, Clapperboard, ListVideo, PlayCircle, Target } from "lucide-react";
import { ApiError, newKey, post, put, type PracticeSet, type Video } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";

export const KIND_LABEL: Record<Video["kind"], string> = {
  intro: "Getting started",
  concept: "The idea",
  words: "Word bank",
  worked: "Worked examples",
  hard: "Hard questions",
  traps: "Traps",
  basics: "Basics",
  short: "Trap in 75 seconds",
  howto: "How to use Examutor",
  promo: "About Examutor",
};

/** A running time in whole minutes; pass the page's `t` for the reader's language (common.minutes). */
export const minutes = (seconds: number, t?: (key: string, vars?: Record<string, string | number>) => string) => {
  const n = Math.max(1, Math.round(seconds / 60));
  return t ? t("common.minutes", { n }) : `${n} min`;
};

// Start the practice set that goes with a video. The server picks the skill, the number of
// questions and the difficulty from the exercise file; the client only names the set.
export function useStartExercise(studentId: string) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  async function start(exerciseId: string) {
    setBusy(exerciseId);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${studentId}/practice-sets`, { exercise_id: exerciseId }, newKey("video"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start practice.");
      setBusy(null);
    }
  }
  return { busy, error, start };
}

// One lecture video: a player with captions once the file is hosted, otherwise a clear
// "video coming" card. Its practice set works either way.
export function VideoCard({ video, studentId }: { video: Video; studentId: string }) {
  const [broken, setBroken] = useState(false);
  const { busy, error, start } = useStartExercise(studentId);
  const playable = video.status === "ready" && video.src && !broken;
  return (
    <div id={`video-${video.label}`} className="scroll-mt-4">
      <Card className="flex flex-col gap-3">
        <div className="flex items-baseline justify-between gap-2">
          <p className="text-sm font-semibold text-primary">
            {KIND_LABEL[video.kind]}
            {video.draft && <span className="ms-2 rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">Draft</span>}
          </p>
          <p className="text-sm text-muted-foreground">{minutes(video.seconds)}</p>
        </div>
        <h3 className="font-display text-2xl leading-[0.95]">{video.title}</h3>
        {playable ? (
          <video
            controls
            preload="metadata"
            playsInline
            className="aspect-video w-full rounded-md bg-black"
            onError={() => setBroken(true)}
          >
            <source src={video.src!} type="video/mp4" />
            {video.captions && <track kind="captions" src={video.captions} srcLang="en" label="English" default />}
          </video>
        ) : (
          <div className="flex aspect-video w-full flex-col items-center justify-center gap-2 rounded-md border border-dashed border-border bg-muted p-4 text-center">
            <Clapperboard aria-hidden className="size-8 text-muted-foreground" />
            <p className="font-semibold">Video coming</p>
            <p className="text-sm text-muted-foreground">
              This video is made and being prepared for the app. The practice below is ready now.
            </p>
          </div>
        )}
        <ErrorNote message={error} />
        {video.exercise && (
          <Button variant="ghost" onClick={() => start(video.exercise!.exercise_id)} disabled={busy !== null}>
            <PlayCircle aria-hidden className="size-5" />
            {busy ? "Starting…" : `${video.exercise.purpose}: ${video.exercise.questions} questions`}
          </Button>
        )}
      </Card>
    </div>
  );
}

/** Save how far a video has been watched: every 15 seconds of play, on pause and at the end. */
function useWatchProgress(studentId: string, video: Video, onSaved: (v: Video) => void) {
  const last = useRef(0);
  const best = useRef(video.seconds_watched ?? 0);
  const done = useRef(!!video.watched);
  useEffect(() => {
    last.current = 0;
    best.current = video.seconds_watched ?? 0;
    done.current = !!video.watched;
  }, [video.label, video.seconds_watched, video.watched]);
  return function report(seconds: number, ended = false, force = false) {
    if (!studentId) return;
    const s = Math.floor(seconds);
    if (!ended && !force && s - last.current < 15) return;
    if (!ended && s <= best.current) return;
    last.current = s;
    best.current = Math.max(best.current, s);
    const completed = ended || s >= video.seconds - 5;
    if (done.current && !completed) return;
    put<{ seconds_watched: number; completed: boolean }>(`/students/${studentId}/videos/${video.label}/progress`, { seconds: s, completed })
      .then((r) => {
        done.current = r.completed;
        onSaved({ ...video, seconds_watched: r.seconds_watched, watched: r.completed });
      })
      .catch(() => undefined); // progress is a convenience; playback never depends on it
  };
}

/**
 * The watch view: one big player, the video's own practice set, previous and next, and the
 * playlist it belongs to (a lesson's videos, or a unit's basics videos) with watched ticks.
 */
export function VideoStage({ studentId, playlist, current, onSelect, heading, after, onWatched }: {
  studentId: string;
  playlist: Video[];
  current: string;
  onSelect: (label: string) => void;
  /** Where the playlist comes from, e.g. "Lesson videos" or a unit title. */
  heading: string;
  /** Shown after the last video: the next step in the path. */
  after?: ReactNode;
  onWatched?: (v: Video) => void;
}) {
  const index = Math.max(0, playlist.findIndex((v) => v.label === current));
  const video = playlist[index];
  const [broken, setBroken] = useState(false);
  const { busy, error, start } = useStartExercise(studentId);
  const report = useWatchProgress(studentId, video, (v) => onWatched?.(v));
  const ref = useRef<HTMLVideoElement>(null);
  const [speed, setSpeed] = useState(1);
  // The label of a video that has just played to its end: the page says so and offers the next one,
  // rather than swapping the player away without a word.
  const [endedLabel, setEndedLabel] = useState<string | null>(null);
  useEffect(() => setSpeed(readSpeed()), []);
  useEffect(() => { setBroken(false); setEndedLabel(null); }, [current]);
  useEffect(() => {
    if (ref.current) ref.current.playbackRate = speed;
  }, [speed, current]);
  if (!video) return null;
  const playable = video.status === "ready" && video.src && !broken;
  const prev = playlist[index - 1];
  const next = playlist[index + 1];
  return (
    <section aria-label="Video" className="flex flex-col gap-4">
      <div className="overflow-hidden rounded-[var(--radius-lg)] bg-black ring-1 ring-hairline">
        {playable ? (
          <video
            key={video.label}
            ref={ref}
            controls
            preload="metadata"
            playsInline
            className="aspect-video w-full bg-black"
            onError={() => setBroken(true)}
            onLoadedMetadata={(e) => {
              e.currentTarget.playbackRate = speed;
              const at = video.seconds_watched ?? 0;
              if (!video.watched && at > 5 && at < video.seconds - 5) e.currentTarget.currentTime = at;
            }}
            onTimeUpdate={(e) => report(e.currentTarget.currentTime)}
            onPause={(e) => report(e.currentTarget.currentTime, false, true)}
            onEnded={(e) => { report(e.currentTarget.currentTime, true); setEndedLabel(video.label); }}
          >
            <source src={video.src!} type="video/mp4" />
            {video.captions && <track kind="captions" src={video.captions} srcLang="en" label="English" default />}
          </video>
        ) : (
          <div className="relative flex aspect-video w-full flex-col items-center justify-center gap-3 bg-[radial-gradient(circle_at_30%_20%,#2e2e2e,#141414_70%)] p-6 text-center">
            <span aria-hidden className="grid size-16 place-items-center rounded-full bg-primary/15 text-primary">
              <Clapperboard className="size-8" />
            </span>
            <p className="font-display text-2xl text-heading sm:text-3xl">Video coming</p>
            <p className="max-w-sm text-sm text-muted-foreground">
              This video is made and being prepared for the app. Its practice set below is ready now.
            </p>
          </div>
        )}
      </div>

      {endedLabel === video.label && (
        <div role="status" className="flex flex-col gap-2 rounded-[var(--radius-lg)] bg-card p-4 ring-2 ring-success sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-center gap-2 font-semibold text-heading"><CheckCircle2 aria-hidden className="size-5 text-success" />Video done and marked watched.</p>
          {next ? (
            <Button onClick={() => onSelect(next.label)}>Play next: {next.title}</Button>
          ) : (
            <p className="text-sm text-muted-foreground">That was the last video in this list.</p>
          )}
        </div>
      )}

      <div className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
          <span className="rounded-full bg-primary px-3 py-1 text-primary-foreground">{KIND_LABEL[video.kind]}</span>
          <span className="rounded-full border border-hairline px-3 py-1 text-muted-foreground">{minutes(video.seconds)}</span>
          {video.captions && playable && (
            <span className="inline-flex items-center gap-1 rounded-full border border-hairline px-3 py-1 text-muted-foreground"><Captions aria-hidden className="size-3.5" />Captions</span>
          )}
          {video.draft && <span className="rounded-full border border-border px-3 py-1 text-muted-foreground">Draft</span>}
          {video.watched && (
            <span className="inline-flex items-center gap-1 rounded-full bg-success/15 px-3 py-1 text-success"><CheckCircle2 aria-hidden className="size-3.5" />Watched</span>
          )}
        </div>
        <h2 className="font-display text-3xl leading-[0.95] sm:text-4xl">{video.title}</h2>
        <p className="text-sm text-muted-foreground">Video {index + 1} of {playlist.length} · {heading}</p>
        {playable && (
          <div role="group" aria-label="Playback speed" className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-muted-foreground">Speed</span>
            {SPEEDS.map((s) => (
              <button
                key={s}
                type="button"
                aria-pressed={s === speed}
                onClick={() => { setSpeed(s); saveSpeed(s); }}
                className={`min-h-9 rounded-full border px-3 text-sm font-medium ${s === speed ? "border-primary bg-primary text-primary-foreground" : "border-hairline text-heading"}`}
              >
                {s}×
              </button>
            ))}
          </div>
        )}
      </div>

      <ErrorNote message={error} />
      {video.exercise && (
        <Card className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center">
          <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground"><Target className="size-5" /></span>
          <div className="flex-1">
            <p className="eyebrow text-primary">Practice set for this video</p>
            <p className="font-semibold text-heading">{video.exercise.purpose}</p>
            <p className="text-sm text-muted-foreground">{video.exercise.questions} questions, marked straight away with an explanation.</p>
          </div>
          <Button onClick={() => start(video.exercise!.exercise_id)} disabled={busy !== null} className="sm:shrink-0">
            <PlayCircle aria-hidden className="size-5" />
            {busy ? "Starting…" : "Start practice"}
          </Button>
        </Card>
      )}

      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={() => prev && onSelect(prev.label)}
          disabled={!prev}
          className="flex min-h-14 items-center gap-2 rounded-full border-2 border-hairline px-4 text-start text-sm hover:border-primary disabled:opacity-40 disabled:hover:border-hairline"
        >
          <ChevronLeft aria-hidden className="size-5 shrink-0" />
          <span className="min-w-0"><span className="block text-xs text-muted-foreground">Previous</span><span className="block truncate font-semibold text-heading">{prev ? prev.title : "Start of list"}</span></span>
        </button>
        <button
          onClick={() => next && onSelect(next.label)}
          disabled={!next}
          className="flex min-h-14 items-center justify-end gap-2 rounded-full border-2 border-primary px-4 text-end text-sm hover:bg-primary/10 disabled:border-hairline disabled:opacity-40"
        >
          <span className="min-w-0"><span className="block text-xs text-muted-foreground">Next video</span><span className="block truncate font-semibold text-heading">{next ? next.title : "End of list"}</span></span>
          <ChevronRight aria-hidden className="size-5 shrink-0" />
        </button>
      </div>
      {!next && after}

      <div className="rounded-[var(--radius-lg)] bg-card p-3">
        <p className="flex items-center gap-2 px-2 pb-2 pt-1 text-sm font-semibold text-heading"><ListVideo aria-hidden className="size-4 text-primary" />{heading}</p>
        <ol className="flex flex-col gap-1">
          {playlist.map((v, i) => (
            <li key={v.label}>
              <button
                onClick={() => onSelect(v.label)}
                aria-current={v.label === video.label ? "true" : undefined}
                className={`flex min-h-12 w-full items-center gap-3 rounded-full px-3 text-start text-sm ${v.label === video.label ? "bg-primary/15 ring-1 ring-primary" : "hover:bg-muted"}`}
              >
                <span aria-hidden className={`grid size-7 shrink-0 place-items-center rounded-full text-xs font-bold ${v.watched ? "bg-success text-background" : v.label === video.label ? "bg-primary text-primary-foreground" : "bg-muted text-heading"}`}>
                  {v.watched ? "✓" : i + 1}
                </span>
                <span className="min-w-0 flex-1">
                  <span className={`block truncate ${v.label === video.label ? "font-semibold text-heading" : ""}`}>{v.title}</span>
                  <span className={`block text-xs ${v.label === video.label ? "text-foreground" : "text-muted-foreground"}`}>{KIND_LABEL[v.kind]} · {minutes(v.seconds)}{v.watched ? " · watched" : (v.seconds_watched ?? 0) > 0 ? " · started" : ""}</span>
                </span>
                {v.exercise && <Target aria-label="Has a practice set" className="size-4 shrink-0 text-muted-foreground" />}
              </button>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
