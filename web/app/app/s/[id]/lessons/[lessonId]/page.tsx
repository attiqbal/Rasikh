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
import { useT } from "@/components/i18n-provider";

// Lesson text uses the same maths layout as practice (exponents, roots, symbols), for the skills that need it.
const isMathSkill = (skillId: string) => /^(MATH|GRE-QR|GM-QR|GM-DI)/.test(skillId);

// A worked example or checkpoint must be finished before Continue; its own component then
// reports when it is. Starting not-ready avoids a frame where Continue is wrongly enabled.
const needsWork = (b: { type: string } | undefined) => b?.type === "worked_example" || b?.type === "checkpoint";

// One block at a time with Continue. Worked examples reveal a step per tap. A checkpoint is a
// real practice question on the lesson's skill, marked by the server like any practice answer.
export default function LessonPlayer({ params }: { params: Promise<{ id: string; lessonId: string }> }) {
  const { id, lessonId } = use(params);
  const t = useT();
  const [lesson, setLesson] = useState<Lesson | null>(null);
  useTabTitle(lesson?.title ?? t("skills.lesson"));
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
  if (!lesson) return <p>{t("common.loading")}</p>;
  const tabs = (
    <div role="tablist" aria-label={t("lesson.views")} className="grid grid-cols-2 gap-1 rounded-full border border-border p-1">
      {(["read", "watch"] as const).map((v) => (
        <button
          key={v}
          role="tab"
          aria-selected={view === v}
          onClick={() => setView(v)}
          className={`min-h-11 rounded-full px-3 text-sm font-semibold ${view === v ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
        >
          {v === "read" ? t("skills.lesson") : t("lesson.videosCount", { n: lesson.videos.length })}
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
        <Crumbs trail={[{ label: t("nav.learn"), href: `/app/s/${id}/lessons` }, { label: lesson.title }]} />
        {tabs}
        <ErrorNote message={error} />
        {lesson.videos.length === 0 && <p>{t("lesson.noVideos")}</p>}
        {current && (
          <VideoStage
            studentId={id}
            playlist={lesson.videos}
            current={current}
            heading={t("lesson.videosHere")}
            onSelect={(l) => {
              setVideoLabel(l);
              window.history.replaceState(null, "", `#video-${l}`);
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
            onWatched={(v) => setLesson({ ...lesson, videos: lesson.videos.map((x) => (x.label === v.label ? v : x)) })}
            after={
              <Card className="flex flex-col gap-3">
                <p className="eyebrow text-primary">{t("lesson.everyVideo")}</p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {!lesson.completed && <Button variant="ghost" onClick={() => setView("read")}>{t("lesson.read")}</Button>}
                  {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("lesson.writeEssay")}</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? t("path.starting") : t("lesson.practise10")}</Button>}
                  {after && (
                    <a href={after.href} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-hairline px-5 font-semibold hover:border-primary sm:col-span-2">
                      {t("lesson.upNext", { title: after.title })}
                    </a>
                  )}
                </div>
              </Card>
            }
          />
        )}
        <Card className="flex flex-col gap-3">
          <h2 className="font-display text-2xl leading-[0.95]">{t("lesson.morePractice")}</h2>
          <p className="text-sm text-muted-foreground">
            {essay ? t("lesson.essayPrompts") : t("lesson.inBank", { n: lesson.questions })}
          </p>
          {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("lesson.writeEssay")}</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? t("path.starting") : t("lesson.practise10")}</Button>}
        </Card>
        <Related id={id} skillId={lesson.skill_id} />
      </div>,
    );
  }
  if (lesson.completed && last) {
    return frame(
      <div className="flex flex-col items-center gap-5 text-center">
        <CheckCircle2 aria-hidden className="size-16 animate-pop text-success" />
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("lesson.done")}</h1>
        <p>{lesson.title}</p>
        <ErrorNote message={error} />
        {essay ? <a href={`/app/s/${id}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("lesson.writeEssay")}</a> : <Button onClick={practiseSkill} disabled={starting}>{starting ? t("path.starting") : t("lesson.practiseSkill")}</Button>}
        {lesson.videos.length > 0 && (
          <Button variant="ghost" onClick={() => setView("watch")}>{t("lesson.videosAndSets")}</Button>
        )}
        {(() => {
          const after = stepAfter(path.view, lesson.skill_id);
          return after ? (
            <a href={after.href} className="w-full rounded-[var(--radius-lg)] bg-card px-5 py-4 text-start ring-2 ring-primary">
              <span className="eyebrow block text-primary">{t("lesson.upNextPath")}</span>
              <span className="block font-display text-2xl text-heading">{after.title}</span>
            </a>
          ) : null;
        })()}
        <div className="w-full text-start"><Related id={id} skillId={lesson.skill_id} /></div>
        <a href={`/app/s/${id}/lessons`} className="font-semibold text-primary underline">{t("lesson.all")}</a>
      </div>,
    );
  }
  const block = lesson.blocks[index];
  return frame(
    <div className="flex flex-col gap-5">
      <Crumbs trail={[{ label: t("nav.learn"), href: `/app/s/${id}/lessons` }, { label: lesson.title }]} />
      {tabs}
      <div className="flex flex-col gap-2">
        <p className="text-sm font-medium text-muted-foreground" aria-live="polite">
          {lesson.title} · {t("lesson.nOf", { n: index + 1, total: lesson.blocks.length })}
        </p>
        <Bar value={index + 1} max={lesson.blocks.length} label={t("lesson.progress")} />
      </div>
      {lesson.unreviewed && (
        <p className="rounded-sm bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
          {t("lesson.draft")}
        </p>
      )}
      <ErrorNote message={error} />
      <BlockView key={`${lesson.lesson_id}-${index}`} block={block} skillId={lesson.skill_id} studentId={id} onReady={setReady} />
      <div data-action-bar="" className="sticky bottom-[4.75rem] z-10 md:bottom-0 -mx-4 bg-background/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6">
        <Button className="w-full" onClick={advance} disabled={!ready}>
          {last ? t("lesson.finish") : t("lesson.continue")}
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
  const t = useT();
  useEffect(() => onReady(true), [onReady]);
  return (
    <Card className="animate-rise flex flex-col gap-3">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      <p className="text-lg leading-relaxed">{block.prompt}</p>
      <a href={`/app/s/${studentId}/writing`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        {t("lesson.openEssay")}
      </a>
      <p className="text-sm text-muted-foreground">{t("lesson.essayCheckpoint")}</p>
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
  const t = useT();
  const [shown, setShown] = useState(0);
  const finished = shown >= steps.length;
  useEffect(() => onReady(finished), [finished, onReady]);
  return (
    <Card className="flex flex-col gap-3">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      <RichText text={block.problem ?? ""} math={math} className="rounded-md bg-muted p-4 text-lg leading-relaxed" />
      {steps.slice(0, shown).map((s, i) => (
        <p key={i} className="animate-rise text-lg leading-relaxed"><span className="font-semibold">{t("lesson.step", { n: i + 1 })} </span><RichText inline text={s} math={math} /></p>
      ))}
      {finished && block.answer && (
        <p className="animate-rise font-semibold" role="status">{t("lesson.answer")} <RichText inline text={block.answer} math={math} /></p>
      )}
      {!finished && (
        <Button variant="ghost" onClick={() => setShown(shown + 1)}>
          {shown === 0 ? t("lesson.firstStep") : t("lesson.nextStep")}
        </Button>
      )}
    </Card>
  );
}

function Checkpoint({ block, skillId, studentId, onReady }: { block: LessonBlock; skillId: string; studentId: string; onReady: (v: boolean) => void }) {
  const [set, setSet] = useState<PracticeSet | null>(null);
  const t = useT();
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [shownAt] = useState(() => Date.now());
  const [sessionKey] = useState(() => newKey("lesson"));

  useEffect(() => onReady(!!set?.items[0]?.answered), [set, onReady]);
  useEffect(() => {
    post<PracticeSet>(`/students/${studentId}/practice-sets`, { skill_id: skillId, count: 1, exam: examOfId(skillId) }, sessionKey)
      .then(setSet)
      .catch((e) => setError(e instanceof ApiError ? e.message : t("lesson.noQuestion")));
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
      setError(e instanceof ApiError ? e.message : t("practice.saveFailed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {block.title && <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{block.title}</h1>}
      {block.prompt && <p className="text-muted-foreground">{block.prompt}</p>}
      <ErrorNote message={error} />
      {!item && !error && <p>{t("lesson.finding")}</p>}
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
            <Button onClick={check} disabled={!draft || busy}>{busy ? t("practice.checking") : t("practice.checkAnswer")}</Button>
          )}
          {item.answered && (
            <Card className="animate-rise flex flex-col gap-2">
              <p className="flex items-center gap-2 font-display text-2xl leading-[0.95]" role="status">
                {item.correct ? (
                  <><CheckCircle2 aria-hidden className="animate-pop text-success" /> {t("practice.correct")}</>
                ) : (
                  <><XCircle aria-hidden className="text-danger" /> {t("practice.notQuite", { answer: correctAnswerText(item.question, item.feedback?.correct_answer) })}</>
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
  const t = useT();
  const nextId = skillOrder[skillOrder.indexOf(skillId) + 1];
  const next = nextId ? skillInfo(nextId) : undefined;
  return (
    <Card className="flex flex-col gap-3">
      <h2 className="font-display text-2xl leading-[0.95]">{t("lesson.keepGoing")}</h2>
      <ul className="flex flex-col gap-2">
        {next && next.section === info?.section && (
          <RelatedLink href={`/app/s/${id}/lessons/LESSON-${next.id}`} label={t("lesson.nextLesson")} detail={next.lesson?.title ?? next.name} />
        )}
        {info?.traps.map((trap) => (
          <RelatedLink key={trap.code} href={`/app/traps/${trap.code}`} label={t("lesson.trapWatch")} detail={trap.name} />
        ))}
        <RelatedLink href={`/app/s/${id}/skills`} label={t("skills.title")} detail={t("lesson.seeSkill")} />
        <RelatedLink href={`/app/s/${id}/cards`} label={t("hub.flashcards")} detail={t("lesson.reviewMissed")} />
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
