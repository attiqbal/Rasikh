"use client";

import { use, useState } from "react";
import { Award, Calculator, Clock, Coffee, DoorOpen, Laptop, ListChecks } from "lucide-react";
import { ApiError, newKey, post, type ExamState } from "@/lib/api";
import { catalogue, outlineOf } from "@/lib/catalogue";
import { sectionName } from "@/lib/sections";
import { useCourse } from "@/components/course";
import { PageTitle } from "@/components/app-nav";
import { LiveExam } from "@/components/live-exam";
import { GmatStart } from "@/components/exam/gmat-start";
import { MockTrendCard } from "@/components/mock-trend";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useLearnData } from "@/components/learn-tracker";
import { ContinueCard, UnitCard, VideoShelf } from "@/components/path-cards";
import { watchHref } from "@/lib/learning-path";

// Who publishes the official practice tests for each course. Students trust the official tests
// most (docs/product/COMPETITOR_REVIEW_2026-12-03.md), so we point to them and never claim to
// replace them (invariant 9). Names only: no links to keep up to date, no affiliation implied.
const OFFICIAL: Record<string, string> = {
  sat: "the College Board (in its Bluebook app)",
  gre: "ETS (its POWERPREP tests)",
  gmat: "GMAC (on mba.com)",
  "cfa-l1": "CFA Institute",
  "cfa-l2": "CFA Institute",
  "cfa-l3": "CFA Institute",
};

// The Mock hub: the full mock first (mock or practice mode), then the exam guide that gets a
// student familiar with the digital SAT (how the test is built, the on-screen tools, pacing,
// test-day skills). The guide's own videos keep the side tracker; this page is the list itself.
export default function MockHub({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const course = useCourse();
  // GMAT runs on its own engine (one question at a time); the SAT and the GRE share the page below.
  const gmat = course.exam === "gmat";
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"mock" | "practice" | null>(null);
  const otherExam = course.exam;
  // What the mock is made of: the SAT's two sections of two modules with a break between, or
  // another course's sections from its own blueprint.
  const outline = outlineOf(course.exam);
  const parts: { id: string; name: string; detail: string }[] = outline
    ? outline.sections.filter((s) => s.questions).map((s) => ({ id: s.id, name: sectionName(s.id), detail: `2 parts · ${s.questions} questions · ${s.minutes} min` }))
    : catalogue.sections.map((s) => ({ id: s.id, name: s.name, detail: `${s.modules} modules · ${s.questions} questions · ${s.minutes} min` }));
  // The mock holds the question sections; an essay task (GRE Analytical Writing) is practised from its lesson.
  const essay = outline?.sections.find((s) => !s.questions);
  const total = outline
    ? outline.sections.filter((s) => s.questions).reduce((n, s) => n + (s.minutes ?? 0), 0)
    : catalogue.sections.reduce((n, s) => n + s.minutes, 0);
  const { lessons, view } = useLearnData(id);
  const guide = view.guide;

  async function start(mode: "mock" | "practice") {
    setBusy(mode);
    setError(null);
    try {
      const exam = await post<ExamState>(`/students/${id}/exams`, { mode, exam: course.exam }, newKey("exam"));
      window.location.href = `/app/exam/${exam.id}`;
    } catch (err) {
      if (err instanceof ApiError && err.code === "exam_running") {
        window.location.href = `/app/exam/${(err.detail as { id: string }).id}`;
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not start the mock. Check your connection and try again.");
      setBusy(null);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageTitle eyebrow="Mock" title="Mock exams">
        {course.isSat
          ? "A full test that runs like test day, with a breakdown of every question. New to the digital SAT? The short videos below show how it works."
          : `A full ${course.short} test that runs like test day, with a breakdown of every question.`}
      </PageTitle>
      <LiveExam studentId={id} />
      <ErrorNote message={error} />
      {gmat && <GmatStart studentId={id} />}
      {!gmat && <Card className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">Full mock exam</h2>
        <ol className="flex flex-col gap-2 text-sm">
          {parts.map((s, i) => (
            <li key={s.id} className="flex flex-col gap-2">
              {i > 0 && course.isSat && (
                <span className="flex items-center justify-between gap-3 rounded-md border border-dashed border-border px-4 py-3">
                  <span className="flex items-center gap-2"><Coffee aria-hidden className="size-4" /> Break</span>
                  <span className="text-muted-foreground">10 min</span>
                </span>
              )}
              <span className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-md bg-muted px-4 py-3">
                <span className="font-semibold text-heading">{i + 1}. {s.name}</span>
                <span className="text-muted-foreground">{s.detail}</span>
              </span>
            </li>
          ))}
        </ol>
        <p className="text-sm text-muted-foreground">
          About {Math.floor(total / 60)} hour{Math.floor(total / 60) === 1 ? "" : "s"} {total % 60} minutes of testing{course.isSat ? ", plus a 10-minute break" : ""}. The second {course.isSat ? "module" : "part"} of each section gets
          easier or harder depending on how the first one went.
          {course.exam === "gre" && " The real GRE has a 1-minute break between sections and a 10-minute break after the third section; this mock has none."}
          {course.isSat && " Each module has 2 unscored questions, as on the real test, and you may finish a module early here (the real test does not allow it)."}
          {essay && <>{" "}The {sectionName(essay.id)} essay is not part of the mock: <a className="font-semibold text-primary underline underline-offset-4" href={`/app/s/${id}/writing`}>write it against the clock here</a>.</>}
        </p>
        <Button onClick={() => start("mock")} disabled={busy !== null}>{busy === "mock" ? "Building your mock…" : "Start a mock exam"}</Button>
        {/* Practice mode only differs from a mock where there is a break to skip (the SAT). */}
        {course.isSat && (
          <Button variant="ghost" onClick={() => start("practice")} disabled={busy !== null}>
            {busy === "practice" ? "Building your mock…" : "Start in practice mode (breaks can be skipped)"}
          </Button>
        )}
        <p className="text-sm text-muted-foreground">Examutor simulation; not an official {course.short} score.</p>
      </Card>}
      <MockTrendCard studentId={id} exam={course.exam} short={course.short} />
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">Before you start</h2>
        <ul className="flex flex-col gap-3 text-sm">
          <Tip icon={<Laptop />}>Use a laptop or tablet if you can, somewhere quiet, as on test day.</Tip>
          <Tip icon={<Clock />}>Our server keeps the clock. It keeps running if you close the tab, so set aside the whole time.</Tip>
          <Tip icon={<Calculator />}>
            {gmat
              ? "Data Insights has an on-screen calculator. Quantitative and Verbal do not, as on the real test."
              : course.exam === "gre"
                ? "Quantitative Reasoning has an on-screen calculator, as on the real test."
                : "Math has a calculator and a formula list on screen. Reading and Writing has a highlighter and line reader."}
          </Tip>
          <Tip icon={<DoorOpen />}>Need to stop? Leave for now and resume from here, or end the test. An ended test is not scored.</Tip>
          <Tip icon={<ListChecks />}>Afterwards you get counts by section, module and skill, where your time went, and every question explained.</Tip>
          <Tip icon={<Award />}>
            Our questions are written for Examutor. Take the official practice tests from {OFFICIAL[course.exam] ?? "the exam body"} as
            well, and save one for the last week before your test.
          </Tip>
        </ul>
      </Card>
      {lessons && otherExam !== "sat" && (
        <section aria-labelledby="know-the-test" className="flex flex-col gap-4">
          <h2 id="know-the-test" className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">Know the test</h2>
          <VideoShelf name="How the test works" blurb="What the test is, how it is scored and how to pace it." videos={lessons.orientation} href={(l) => watchHref(id, l, "mock")} />
          <VideoShelf name="Test-day skills" blurb="Pacing, guessing and staying calm on the day." videos={lessons.library?.test_day ?? []} href={(l) => watchHref(id, l, "mock")} />
        </section>
      )}
      {lessons && otherExam === "sat" && ( // the exam guide and app videos are about the digital SAT
        <section aria-labelledby="know-the-test" className="flex flex-col gap-4">
          <div className="flex flex-col gap-1">
            <h2 id="know-the-test" className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">{guide.title}</h2>
            <p className="text-sm text-muted-foreground">{guide.summary} {guide.done} of {guide.total} watched.</p>
          </div>
          {view.guideNext && (
            <ContinueCard step={view.guideNext} unit={guide.units.find((u) => u.steps.includes(view.guideNext!))} label="Watch next" />
          )}
          <ol className="flex flex-col gap-4">
            {guide.units.map((u, i) => (
              <li key={u.id}>
                <UnitCard unit={u} number={i + 1} open={u.steps.some((st) => st.key === view.guideNext?.key)} checking={false} onCheck={() => undefined} />
              </li>
            ))}
          </ol>
          <VideoShelf
            name="How to use Examutor"
            blurb="Short guides to every part of the app, the mock included."
            videos={lessons.library?.app ?? []}
            href={(l) => watchHref(id, l, "mock")}
          />
          <VideoShelf
            name="About Examutor"
            blurb="What Examutor is and who it is for."
            videos={lessons.library?.promo ?? []}
            href={(l) => watchHref(id, l, "mock")}
          />
        </section>
      )}
    </div>
  );
}

function Tip({ icon, children }: { icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <li className="flex gap-3">
      <span aria-hidden className="mt-0.5 text-primary [&>svg]:size-5">{icon}</span>
      <span>{children}</span>
    </li>
  );
}
