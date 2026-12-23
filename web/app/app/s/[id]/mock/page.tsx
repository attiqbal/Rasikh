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
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

// Who publishes the official practice tests for each course. Students trust the official tests
// most (docs/product/COMPETITOR_REVIEW_2026-12-03.md), so we point to them and never claim to
// replace them (invariant 9). Names only: no links to keep up to date, no affiliation implied.
// Message keys under mock.official.
const OFFICIAL: Record<string, string> = {
  sat: "sat",
  gre: "gre",
  gmat: "gmat",
  "cfa-l1": "cfa",
  "cfa-l2": "cfa",
  "cfa-l3": "cfa",
};

// The Mock hub: the full mock first (mock or practice mode), then the exam guide that gets a
// student familiar with the digital SAT (how the test is built, the on-screen tools, pacing,
// test-day skills). The guide's own videos keep the side tracker; this page is the list itself.
export default function MockHub({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const course = useCourse();
  const t = useT();
  // GMAT runs on its own engine (one question at a time); the SAT and the GRE share the page below.
  const gmat = course.exam === "gmat";
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"mock" | "practice" | null>(null);
  const otherExam = course.exam;
  // What the mock is made of: the SAT's two sections of two modules with a break between, or
  // another course's sections from its own blueprint.
  const outline = outlineOf(course.exam);
  const parts: { id: string; name: string; detail: string }[] = outline
    ? outline.sections.filter((s) => s.questions).map((s) => ({ id: s.id, name: sectionName(s.id, t), detail: t("mock.partsDetail", { q: s.questions ?? 0, min: s.minutes ?? 0 }) }))
    : catalogue.sections.map((s) => ({ id: s.id, name: s.name, detail: t("mock.modulesDetail", { m: s.modules, q: s.questions, min: s.minutes }) }));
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
      setError(err instanceof ApiError ? err.message : t("mock.startFailed"));
      setBusy(null);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageTitle eyebrow={t("nav.mock")} title={t("report.mockExams")}>
        {course.isSat ? t("mock.introSat") : t("mock.intro", { exam: course.short })}
      </PageTitle>
      <LiveExam studentId={id} />
      <ErrorNote message={error} />
      {gmat && <GmatStart studentId={id} />}
      {!gmat && <Card className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">{t("mock.fullMock")}</h2>
        <ol className="flex flex-col gap-2 text-sm">
          {parts.map((s, i) => (
            <li key={s.id} className="flex flex-col gap-2">
              {i > 0 && course.isSat && (
                <span className="flex items-center justify-between gap-3 rounded-md border border-dashed border-border px-4 py-3">
                  <span className="flex items-center gap-2"><Coffee aria-hidden className="size-4" /> {t("exam.break")}</span>
                  <span className="text-muted-foreground">{t("mock.tenMin")}</span>
                </span>
              )}
              <span className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 rounded-md bg-muted px-4 py-3">
                <span className="font-semibold text-heading">{i + 1}. <bdi>{s.name}</bdi></span>
                <span className="text-muted-foreground">{s.detail}</span>
              </span>
            </li>
          ))}
        </ol>
        <p className="text-sm text-muted-foreground">
          {t("mock.length", { h: Math.floor(total / 60), m: total % 60 })}{course.isSat ? t("mock.plusBreak") : ""}.{" "}
          {course.isSat ? t("mock.adaptiveModule") : t("mock.adaptivePart")}
          {course.exam === "gre" && ` ${t("mock.greBreaks")}`}
          {course.isSat && ` ${t("mock.satUnscored")}`}
          {essay && <>{" "}{richT(t("mock.essay", { section: sectionName(essay.id, t) }), { link: <a className="font-semibold text-primary underline underline-offset-4" href={`/app/s/${id}/writing`}>{t("mock.essayLink")}</a> })}</>}
        </p>
        <Button onClick={() => start("mock")} disabled={busy !== null}>{busy === "mock" ? t("mock.building") : t("mock.start")}</Button>
        {/* Practice mode only differs from a mock where there is a break to skip (the SAT). */}
        {course.isSat && (
          <Button variant="ghost" onClick={() => start("practice")} disabled={busy !== null}>
            {busy === "practice" ? t("mock.building") : t("mock.startPractice")}
          </Button>
        )}
        <p className="text-sm text-muted-foreground">{t("mock.notOfficial", { name: t("common.brand"), exam: course.short })}</p>
      </Card>}
      <MockTrendCard studentId={id} exam={course.exam} short={course.short} />
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">{t("mock.beforeStart")}</h2>
        <ul className="flex flex-col gap-3 text-sm">
          <Tip icon={<Laptop />}>{t("mock.tipDevice")}</Tip>
          <Tip icon={<Clock />}>{t("mock.tipClock")}</Tip>
          <Tip icon={<Calculator />}>
            {gmat
              ? t("mock.tipCalcGmat")
              : course.exam === "gre"
                ? t("mock.tipCalcGre")
                : t("mock.tipCalcSat")}
          </Tip>
          <Tip icon={<DoorOpen />}>{t("mock.tipStop")}</Tip>
          <Tip icon={<ListChecks />}>{t("mock.tipAfter")}</Tip>
          <Tip icon={<Award />}>
            {t("mock.tipOfficial", { name: t("common.brand"), body: t(`mock.official.${OFFICIAL[course.exam] ?? "other"}`) })}
          </Tip>
        </ul>
      </Card>
      {lessons && otherExam !== "sat" && (
        <section aria-labelledby="know-the-test" className="flex flex-col gap-4">
          <h2 id="know-the-test" className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">{t("mock.knowTest")}</h2>
          <VideoShelf name={t("mock.howWorks")} blurb={t("mock.howWorksBlurb")} videos={lessons.orientation} href={(l) => watchHref(id, l, "mock")} />
          <VideoShelf name={t("mock.testDay")} blurb={t("mock.testDayBlurb")} videos={lessons.library?.test_day ?? []} href={(l) => watchHref(id, l, "mock")} />
        </section>
      )}
      {lessons && otherExam === "sat" && ( // the exam guide and app videos are about the digital SAT
        <section aria-labelledby="know-the-test" className="flex flex-col gap-4">
          <div className="flex flex-col gap-1">
            <h2 id="know-the-test" className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">{guide.title}</h2>
            <p className="text-sm text-muted-foreground">{guide.summary} {t("mock.watched", { n: guide.done, total: guide.total })}</p>
          </div>
          {view.guideNext && (
            <ContinueCard step={view.guideNext} unit={guide.units.find((u) => u.steps.includes(view.guideNext!))} label={t("mock.watchNext")} />
          )}
          <ol className="flex flex-col gap-4">
            {guide.units.map((u, i) => (
              <li key={u.id}>
                <UnitCard unit={u} number={i + 1} open={u.steps.some((st) => st.key === view.guideNext?.key)} checking={false} onCheck={() => undefined} />
              </li>
            ))}
          </ol>
          <VideoShelf
            name={t("mock.howToUse", { name: t("common.brand") })}
            blurb={t("mock.howToUseBlurb")}
            videos={lessons.library?.app ?? []}
            href={(l) => watchHref(id, l, "mock")}
          />
          <VideoShelf
            name={t("mock.about", { name: t("common.brand") })}
            blurb={t("mock.aboutBlurb", { name: t("common.brand") })}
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
