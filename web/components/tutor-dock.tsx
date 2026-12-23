"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { usePathname } from "next/navigation";
import { MessageCircle, X } from "lucide-react";
import { get, type Lesson } from "@/lib/api";
import { LessonAsk } from "./lesson-ask";
import { useT } from "@/components/i18n-provider";
import { tabFor } from "@/components/app-nav";
import { useSchoolMe } from "@/lib/school-me";
import { useMe } from "@/lib/session";
import { usesSchool } from "@/lib/school-nav";

// A floating "Ask tutor" chat that stays on every app page, like a chat window. Pages say what the
// student is looking at (a lesson, or a video of a lesson) and the dock asks about that lesson.
export type TutorPage = { studentId: string; lessonId: string; block?: number } | null;

let page: TutorPage = null;
const listeners = new Set<() => void>();
function setPage(next: TutorPage) {
  if (JSON.stringify(next) === JSON.stringify(page)) return;
  page = next;
  listeners.forEach((l) => l());
}

/** Call from a page that has a lesson in view. Clears itself when the page goes away. */
export function useTutorPage(next: TutorPage) {
  const key = next ? `${next.studentId}|${next.lessonId}|${next.block ?? ""}` : "";
  useEffect(() => {
    setPage(next);
    return () => setPage(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
}

export function TutorDock() {
  const here = useSyncExternalStore((cb) => { listeners.add(cb); return () => { listeners.delete(cb); }; }, () => page, () => null);
  const pathname = usePathname();
  const school = useSchoolMe();
  const { me } = useMe();
  const t = useT();
  const [open, setOpen] = useState(false);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const studentId = here?.studentId;
  const lessonId = here?.lessonId;

  useEffect(() => {
    if (!studentId || !lessonId) { setLesson(null); return; }
    let live = true;
    get<Lesson>(`/students/${studentId}/lessons/${lessonId}`)
      .then((l) => { if (live) setLesson(l); })
      .catch(() => { if (live) setLesson(null); });
    return () => { live = false; };
  }, [studentId, lessonId]);

  // Never during a mock exam: the tutor is off there.
  if (/\/(mock|exam)(\/|$)/.test(pathname)) return null;
  // Never on Rasikh pupil screens: a pupil's words go to an AI only where their school has
  // turned AI help on (WS3 pupils.ai_help_enabled), and checks are never helped.
  if (pathname.startsWith("/app/pupil")) return null;
  // This tutor teaches exam preparation. People here through a school (and anyone we are still
  // looking up, or who studies nothing here yet) see it only inside exam preparation.
  if ((school === undefined || usesSchool(school) || me.students.length === 0) && tabFor(pathname) === null) return null;
  return (
    <div className="tutor-dock fixed end-4 z-40 flex flex-col items-end gap-3 md:end-6">
      {open && (
        <div role="dialog" aria-label={t("tutor.ask")} className="flex max-h-[70vh] w-[min(22rem,calc(100vw-2rem))] flex-col gap-3 overflow-y-auto rounded-[var(--radius-lg)] border border-border bg-background p-4 shadow-xl">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-semibold">{t("tutor.ask")}</h2>
            <button type="button" aria-label={t("dock.close")} onClick={() => setOpen(false)} className="grid size-9 place-items-center rounded-full hover:bg-accent">
              <X aria-hidden className="size-5" />
            </button>
          </div>
          {here && lesson ? (
            <>
              <p className="text-sm text-muted-foreground">{t("dock.about", { title: lesson.title })}</p>
              <LessonAsk
                key={lesson.lesson_id}
                startOpen
                studentId={here.studentId}
                lessonId={lesson.lesson_id}
                block={here.block ?? Math.min(lesson.furthest_block, Math.max(lesson.blocks.length - 1, 0))}
                available={lesson.ask.available}
                reason={lesson.ask.reason}
                ai={lesson.ask.ai ?? false}
              />
            </>
          ) : (
            <p className="text-sm text-muted-foreground">
              {t("dock.empty", { hint: t("tutor.getHint") })}
            </p>
          )}
        </div>
      )}
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={t("dock.chat")}
        title={t("dock.chat")}
        // A small round button on phones so it never covers a page's buttons; labelled from md up.
        className="inline-flex size-12 items-center justify-center gap-2 rounded-full bg-primary font-semibold text-primary-foreground shadow-lg ring-4 ring-background md:size-auto md:min-h-12 md:px-5"
      >
        <MessageCircle aria-hidden className="size-5" />
        <span className="hidden md:inline">{t("dock.chat")}</span>
      </button>
    </div>
  );
}
