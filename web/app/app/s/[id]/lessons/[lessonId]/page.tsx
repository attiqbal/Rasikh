"use client";

import { use, useCallback, useEffect, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { ApiError, get, newKey, post, put, type Lesson, type LessonBlock, type PracticeItem, type PracticeSet } from "@/lib/api";
import { AnswerEntry, QuestionBody } from "@/components/question-view";
import { Bar } from "@/components/progress";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { VideoStage } from "@/components/video";
import { useTutorPage } from "@/components/tutor-dock";
import { LearnFrame, useLearnData } from "@/components/learn-tracker";
import { examOfId, isEssaySkill } from "@/lib/courses";
import { stepAfter } from "@/lib/learning-path";
import { Crumbs } from "@/components/app-nav";
import { skillInfo, skillOrder } from "@/lib/catalogue";
import { RichText } from "@/components/rich-text";
import { correctAnswerText } from "@/lib/answer-text";

// Lesson text uses the same maths layout as practice (exponents, roots, symbols), for the skills that need it.
const isMathSkill = (skillId: string) => /^(MATH|GRE-QR|GM-QR|GM-DI)/.test(skillId);

// A worked example or checkpoint must be finished before Continue; its own component then
// reports when it is. Starting not-ready avoids a frame where Continue is wrongly enabled.
const needsWork = (b: { type: string } | undefined) => b?.type === "worked_example" || b?.type === "checkpoint";

// One block at a time with Continue. Worked examples reveal a step per tap. A checkpoint is a
// real practice question on the lesson's skill, marked by the server like any practice answer.
export default function LessonPlayer({ params }: { params: Promise<{ id: string; lessonId: string }> }) {
  const { id, lessonId } = use(params);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  useTabTitle(lesson?.title ?? "Lesson");
  const [index, setIndex] = useState(0);
  useTutorPage({ studentId: id, lessonId, block: lesson ? Math.min(index, Math.max(lesson.blocks.length - 1, 0)) : 0 });
  const [ready, setReady] = useState(true);
  const [error, setError] = useState<string | null>(null);
  // "read" steps through the lesson; "watch" shows the skill's videos and their practice sets.
  const [view, setView] = useState<"read" | "watch">("read");
  const [starting, setStarting] = useState(false);
  const [videoLabel, setVideoLabel] = useState<string | null>(null);
  const path = useLearnData(id);

  useEffect(() => {
    const h = window.location.hash;
    if (h.startsWith("#video")) setView("watch");
    if (h.startsWith("#video-")) setVideoLabel(h.slice("#video-".length));
  }, []);

  // Pin the video being watched: marking it watched must not make the page jump to the next unwatched one.
  useEffect(() => {
    if (view !== "watch" || videoLabel || !lesson) return;
    const first = lesson.videos.find((v) => !v.watched) ?? lesson.videos[0];
    if (first) setVideoLabel(first.label);
  }, [view, videoLabel, lesson]);

  useEffect(() => {
    get<Lesson>(`/students/${id}/lessons/${lessonId}`)
      .then((l) => {
        setLesson(l);
        const start = l.completed ? 0 : Math.min(l.furthest_block, l.blocks.length - 1);
        setIndex(start);
        setReady(!needsWork(l.blocks[start]));
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load this lesson."));
  }, [id, lessonId]);

  const last = !!lesson && index === lesson.blocks.length - 1;
  const advance = useCallback(async () => {
    if (!lesson) return;
    const target = last ? index : index + 1;
    try {
      await put(`/students/${id}/lessons/${lessonId}/progress`, { furthest_block: target, completed: last });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save your place.");
    }
    if (last) setLesson({ ...lesson, completed: true });
    else {
      setIndex(target);
      setReady(!needsWork(lesson.blocks[target]));
    }
  }, [lesson, last, index, id, lessonId]);

  const essay = lesson ? isEssaySkill(lesson.skill_id) : false;

  async function practiseSkill() {
    if (!lesson) return;
    setStarting(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: lesson.skill_id, count: 10, exam: examOfId(lesson.skill_id) }, newKey("lesson-skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start practice.");
      setStarting(false);
    }
  }

  if (error && !lesson) return <ErrorNote message={error} />;
  if (!lesson) return <p>Loading…</p>;
  const tabs = (
    <div role="tablist" aria-label="Lesson views" className="grid grid-cols-2 gap-1 rounded-full border border-border p-1">
      {(["read", "watch"] as const).map((v) => (
        <button
          key={v}
          role="tab"
          aria-selected={view === v}
          onClick={() => setView(v)}
          className={`min-h-11 rounded-full px-3 text-sm font-semibold ${view === v ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
        >
          {v === "read" ? "Lesson" : `Videos (${lesson.videos.length})`}
        </button>
      ))}
    </div>
  );
  const frame = (body: React.ReactNode) => (
    <LearnFrame studentId={id} current={lesson.skill_id} view={path.view}>{body}</LearnFrame>
  );
  if (view === "watch") {
    const first = lesson.videos.find((v) => !v.watched) ?? lesson.videos[0];
    const current = lesson.videos.some((v) => v.label === videoLabel) ? videoLabel! : first?.label;
    const after = stepAfter(path.view, lesson.skill_id);
    return frame(
      <div className="flex flex-col gap-5">
        <Crumbs trail={[{ label: "Learn", href: `/app/s/${id}/lessons` }, { label: lesson.title }]} />
        {tabs}
        <ErrorNote message={error} />
        {lesson.videos.length === 0 && <p>No videos for this skill yet.</p>}
        {current && (
          <VideoStage
            studentId={id}
            playlist={lesson.videos}
            current={current}
            heading="Videos in this lesson"
            onSelect={(l) => {
              setVideoLabel(l);
              window.history.replaceState(null, "", `#video-${l}`);
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
            onWatched={(v) => setLesson({ ...lesson, videos: lesson.videos.map((x) => (x.label === v.label ? v : x)) })}
            after={
              <Card className="flex flex-col gap-3">
                <p className="eyebrow text-primary">That is every video in this lesson</p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {!lesson.completed && <Button variant="ghost" onClick={() => setView("read")}>Read the lesson</Button>}
                  {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">Write a timed essay</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? "Starting…" : "Practise 10 questions"}</Button>}
                  {after && (
                    <a href={after.href} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-hairline px-5 font-semibold hover:border-primary sm:col-span-2">
                      Up next: {after.title}
                    </a>
                  )}
                </div>
              </Card>
            }
          />
        )}
        <Card className="flex flex-col gap-3">
          <h2 className="font-display text-2xl leading-[0.95]">More practice</h2>
          <p className="text-sm text-muted-foreground">
            {essay ? "Twenty essay prompts with a 30-minute timer and a checklist to judge your essay by." : `${lesson.questions} questions on this skill in the bank. Each set mixes ones you have not seen yet.`}
          </p>
          {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">Write a timed essay</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? "Starting…" : "Practise 10 questions"}</Button>}
        </Card>
        <Related id={id} skillId={lesson.skill_id} />
      </div>,
    );
  }
  if (lesson.completed && last) {
    return frame(
      <div className="flex flex-col items-center gap-5 text-center">
        <CheckCircle2 aria-hidden className="size-16 animate-pop text-success" />
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Lesson done</h1>
        <p>{lesson.title}</p>
        <ErrorNote message={error} />
        {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">Write a timed essay</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? "Starting…" : "Practise this skill (10 questions)"}</Button>}
        {lesson.videos.length > 0 && (
          <Button variant="ghost" onClick={() => setView("watch")}>Videos and practice sets</Button>
        )}
        {(() => {
          const after = stepAfter(path.view, lesson.skill_id);
          return after ? (
            <a href={after.href} className="w-full rounded-[var(--radius-lg)] bg-card px-5 py-4 text-start ring-2 ring-primary">
              <span className="eyebrow block text-primary">Up next in your path</span>
              <span className="block font-display text-2xl text-heading">{after.title}</span>
            </a>
          ) : null;
        })()}
        <div className="w-full text-start"><Related id={id} skillId={lesson.skill_id} /></div>
        <a href={`/app/s/${id}/lessons`} className="font-semibold text-primary underline">All lessons</a>
      </div>,
    );
  }
  const block = lesson.blocks[index];
  return frame(
    <div className="flex flex-col gap-5">
      <Crumbs trail={[{ label: "Learn", href: `/app/s/${id}/lessons` }, { label: lesson.title }]} />
      {tabs}
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium text-muted-foreground" aria-live="polite">
          {lesson.title} · {index + 1} of {lesson.blocks.length}
        </p>
        <Bar value={index + 1} max={lesson.blocks.length} label="Lesson progress" />
      </div>
      {lesson.unreviewed && (
        <p className="rounded-sm bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
          Draft lesson, not yet approved by a reviewer. Private testing only.
        </p>
      )}
      <ErrorNote message={error} />
      <BlockView key={`${lesson.lesson_id}-${index}`} block={block} skillId={lesson.skill_id} studentId={id} onReady={setReady} />
      <div data-action-bar="" className="sticky bottom-[4.75rem] z-10 md:bottom-0 -mx-4 bg-background/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6">
        <Button className="w-full" onClick={advance} disabled={!ready}>
          {last ? "Finish lesson" : "Continue"}
        </Button>
      </div>
    </div>,
  );
}

function BlockView({ block, skillId, studentId, onReady }: { block: LessonBlock; skillId: string; studentId: string; onReady: (v: boolean) => void }) {
  if (block.type === "worked_example") return <Worked block={block} math={isMathSkill(skillId)} onReady={onReady} />;
  if (block.type === "checkpoint" && isEssaySkill(skillId)) return <EssayCheckpoint block={block} studentId={studentId} onReady={onReady} />;
  if (block.type === "checkpoint") return <Checkpoint block={block} skillId={skillId} studentId={studentId} onReady={onReady} />;
  return <Reading block={block} math={isMathSkill(skillId)} onReady={onReady} />;
}

/** An essay skill has no question to draw: its checkpoint sends the student to the timed essay page. */
function EssayCheckpoint({ block, studentId, onReady }: { block: LessonBlock; studentId: string; onReady: (v: boolean) => void }) {
  useEffect(() => onReady(true), [onReady]);
  return (
    <Card className="animate-rise flex flex-col gap-3">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      <p className="text-lg leading-relaxed">{block.prompt}</p>
      <a href={`/app/s/${studentId}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        Open essay practice
      </a>
      <p className="text-sm text-muted-foreground">Twenty prompts, a 30-minute timer and a checklist to judge your essay by. You can also carry on with the lesson and come back.</p>
    </Card>
  );
}

function Reading({ block, math, onReady }: { block: LessonBlock; math: boolean; onReady: (v: boolean) => void }) {
  useEffect(() => onReady(true), [onReady]);
  return (
    <Card className="animate-rise flex flex-col gap-3">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      {block.body?.split("\n\n").map((p, i) => (
        <RichText key={i} text={p} math={math} className="text-lg leading-relaxed" />
      ))}
      {block.items && (
        <ul className="list-disc ps-5 text-lg leading-relaxed">
          {block.items.map((it, i) => <li key={i}><RichText inline text={it} math={math} /></li>)}
        </ul>
      )}
    </Card>
  );
}

function Worked({ block, math, onReady }: { block: LessonBlock; math: boolean; onReady: (v: boolean) => void }) {
  const steps = block.steps ?? [];
  const [shown, setShown] = useState(0);
  const finished = shown >= steps.length;
  useEffect(() => onReady(finished), [finished, onReady]);
  return (
    <Card className="flex flex-col gap-3">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      <RichText text={block.problem ?? ""} math={math} className="rounded-md bg-muted p-4 text-lg leading-relaxed" />
      {steps.slice(0, shown).map((s, i) => (
        <p key={i} className="animate-rise text-lg leading-relaxed"><span className="font-semibold">Step {i + 1}. </span><RichText inline text={s} math={math} /></p>
      ))}
      {finished && block.answer && (
        <p className="animate-rise font-semibold" role="status">Answer: <RichText inline text={block.answer} math={math} /></p>
      )}
      {!finished && (
        <Button variant="ghost" onClick={() => setShown(shown + 1)}>
          {shown === 0 ? "Show first step" : "Show next step"}
        </Button>
      )}
    </Card>
  );
}

function Checkpoint({ block, skillId, studentId, onReady }: { block: LessonBlock; skillId: string; studentId: string; onReady: (v: boolean) => void }) {
  const [set, setSet] = useState<PracticeSet | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [shownAt] = useState(() => Date.now());
  const [sessionKey] = useState(() => newKey("lesson"));

  useEffect(() => onReady(!!set?.items[0]?.answered), [set, onReady]);
  useEffect(() => {
    post<PracticeSet>(`/students/${studentId}/practice-sets`, { skill_id: skillId, count: 1, exam: examOfId(skillId) }, sessionKey)
      .then(setSet)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load a question. You can continue."));
  }, [studentId, skillId, sessionKey]);

  // If no question could load, let the student carry on rather than getting stuck.
  useEffect(() => { if (error && !set) onReady(true); }, [error, set, onReady]);

  const item: PracticeItem | undefined = set?.items[0];
  async function check() {
    if (!set || !item || !draft || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await put<{ correct: boolean; your_answer: string; feedback: PracticeItem["feedback"] }>(
        `/practice-sets/${set.id}/items/${item.position}`,
        { answer: draft, time_ms: Date.now() - shownAt },
      );
      setSet({ ...set, items: [{ ...item, answered: true, your_answer: r.your_answer, correct: r.correct, feedback: r.feedback }] });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that answer.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      {block.prompt && <p className="text-muted-foreground">{block.prompt}</p>}
      <ErrorNote message={error} />
      {!item && !error && <p>Finding a question…</p>}
      {item && (
        <>
          <QuestionBody q={item.question} />
          <AnswerEntry
            key={item.position}
            q={item.question}
            value={item.answered ? (item.your_answer ?? null) : draft || null}
            disabled={item.answered}
            correct={item.answered ? item.feedback?.correct_answer : undefined}
            onChange={(v) => setDraft(v ?? "")}
          />
          {!item.answered && (
            <Button onClick={check} disabled={!draft || busy}>{busy ? "Checking…" : "Check answer"}</Button>
          )}
          {item.answered && (
            <Card className="animate-rise flex flex-col gap-2">
              <p className="flex items-center gap-2 font-display text-2xl leading-[0.95]" role="status">
                {item.correct ? (
                  <><CheckCircle2 aria-hidden className="animate-pop text-success" /> Correct</>
                ) : (
                  <><XCircle aria-hidden className="text-danger" /> Not quite. The answer is {correctAnswerText(item.question, item.feedback?.correct_answer)}.</>
                )}
              </p>
              {item.feedback?.explanation && <RichText text={item.feedback.explanation} math={isMathSkill(skillId)} />}
            </Card>
          )}
        </>
      )}
    </div>
  );
}

/** Where to go after a lesson: the next lesson in the course, the traps on this skill, and the rest. */
function Related({ id, skillId }: { id: string; skillId: string }) {
  const info = skillInfo(skillId);
  const nextId = skillOrder[skillOrder.indexOf(skillId) + 1];
  const next = nextId ? skillInfo(nextId) : undefined;
  return (
    <Card className="flex flex-col gap-3">
      <h2 className="font-display text-2xl leading-[0.95]">Keep going</h2>
      <ul className="flex flex-col gap-2">
        {next && next.section === info?.section && (
          <RelatedLink href={`/app/s/${id}/lessons/LESSON-${next.id}`} label="Next lesson" detail={next.lesson?.title ?? next.name} />
        )}
        {info?.traps.map((t) => (
          <RelatedLink key={t.code} href={`/app/traps/${t.code}`} label="Trap to watch for" detail={t.name} />
        ))}
        <RelatedLink href={`/app/s/${id}/skills`} label="Skill map" detail="See how this skill is going" />
        <RelatedLink href={`/app/s/${id}/cards`} label="Flashcards" detail="Review the questions you missed" />
      </ul>
    </Card>
  );
}

function RelatedLink({ href, label, detail }: { href: string; label: string; detail: string }) {
  return (
    <li>
      <a href={href} className="flex min-h-12 flex-col justify-center rounded-md border border-border px-4 py-2 hover:border-primary">
        <span className="text-xs font-semibold uppercase tracking-wide text-primary">{label}</span>
        <span className="font-medium text-heading">{detail}</span>
      </a>
    </li>
  );
}
