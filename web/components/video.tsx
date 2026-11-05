"use client";

import { useState } from "react";
import { Clapperboard, PlayCircle } from "lucide-react";
import { ApiError, newKey, post, type PracticeSet, type Video } from "@/lib/api";
import { Button, Card, ErrorNote } from "@/components/ui";

const KIND_LABEL: Record<Video["kind"], string> = {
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

export const minutes = (seconds: number) => `${Math.max(1, Math.round(seconds / 60))} min`;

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
            {video.draft && <span className="ml-2 rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">Draft</span>}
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
