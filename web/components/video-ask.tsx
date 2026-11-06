"use client";

import { useEffect, useState } from "react";
import { get, type Lesson } from "@/lib/api";
import { LessonAsk } from "./lesson-ask";

// "Ask tutor" under a video. It uses the topic's lesson notes, up to the section the student has
// reached, so the tutor never gives away what the lesson has not shown yet.
export function VideoAsk({ studentId, lessonId }: { studentId: string; lessonId: string }) {
  const [lesson, setLesson] = useState<Lesson | null>(null);
  useEffect(() => {
    let live = true;
    get<Lesson>(`/students/${studentId}/lessons/${lessonId}`)
      .then((l) => { if (live) setLesson(l); })
      .catch(() => undefined);
    return () => { live = false; };
  }, [studentId, lessonId]);
  if (!lesson) return null;
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">Confused by something in the video? Ask about {lesson.title}.</p>
      <LessonAsk
        key={lessonId}
        studentId={studentId}
        lessonId={lessonId}
        block={Math.min(lesson.furthest_block, Math.max(lesson.blocks.length - 1, 0))}
        available={lesson.ask.available}
        reason={lesson.ask.reason}
        ai={lesson.ask.ai ?? false}
      />
    </div>
  );
}
