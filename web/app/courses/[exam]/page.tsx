import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { BookOpen, Calculator, Clock, ListChecks, Route, Shuffle, Undo2 } from "lucide-react";
import { breadcrumbJsonLd, courseJsonLd, pageMeta } from "@/lib/site";
import { GuidesBand } from "@/components/blog-view";
import { postsFor } from "@/lib/blog-data";
import type { BlogExam } from "@/lib/blog";
import { JsonLd } from "@/components/json-ld";
import { exams, liveExams, outlineOf } from "@/lib/catalogue";
import { sectionName } from "@/lib/sections";
import { ClosingCta, PageHero, PrimaryButton, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

// Signed-out course page of every live course except the SAT (which keeps its own, richer page):
// the test format and the full skill outline, from the exam's own blueprint in lib/catalogue.json.
// Facts about each test come from its blueprint/test_structure.json (checked against the exam
// owner's public pages); nothing here claims an official score (CLAUDE.md invariant 9).

type Fact = { icon: React.ReactNode; title: string; body: string };
const COPY: Record<string, { intro: string; format: string; facts: Fact[] }> = {
  gre: {
    intro: "The whole General Test, skill by skill: one essay task, then Verbal and Quantitative Reasoning in two parts each.",
    format: "One Analyze an Issue essay first, then Verbal Reasoning and Quantitative Reasoning, each in two timed parts. How you do in the first part decides how hard the second one is.",
    facts: [
      { icon: <Route />, title: "Adaptive by section", body: "Our mocks use the same two-part idea, so the second part gets easier or harder as it would on the day." },
      { icon: <Calculator />, title: "Calculator on screen", body: "Quantitative Reasoning has a basic on-screen calculator, as the real test does." },
      { icon: <Undo2 />, title: "Skip, mark and come back", body: "Inside a part you can skip a question, mark it for review and change answers until time runs out." },
    ],
  },
  gmat: {
    intro: "The Focus Edition, skill by skill: Quantitative Reasoning, Verbal Reasoning and Data Insights.",
    format: "Three sections of 45 minutes each, 64 questions in all, in the order you choose, with one optional 10-minute break. Each next question depends on how you answered the ones before.",
    facts: [
      { icon: <Shuffle />, title: "Your section order", body: "Pick the order of the three sections before you start, the same choice you get on the day." },
      { icon: <Undo2 />, title: "Review and edit", body: "At the end of a section, if time remains, review your bookmarked questions and change up to three answers." },
      { icon: <Calculator />, title: "Calculator where allowed", body: "Data Insights has an on-screen calculator. Quantitative Reasoning has none, as on the real test." },
    ],
  },
};

const courseExams = liveExams.filter((e) => e.id !== "sat" && outlineOf(e.id) && COPY[e.id]);

export const dynamicParams = false;
export function generateStaticParams() {
  return courseExams.map((e) => ({ exam: e.id }));
}

export async function generateMetadata({ params }: { params: Promise<{ exam: string }> }): Promise<Metadata> {
  const { exam: id } = await params;
  const exam = exams.find((e) => e.id === id);
  const outline = outlineOf(id);
  if (!exam || !outline) return {};
  return pageMeta(
    `/courses/${id}`,
    `${exam.name} course`,
    `Every ${exam.short} skill with a step-by-step lesson and practice questions, plus timed mock exams that run like test day. Start free.`,
  );
}

export default async function Course({ params }: { params: Promise<{ exam: string }> }) {
  const { exam: id } = await params;
  const exam = courseExams.find((e) => e.id === id);
  const outline = outlineOf(id);
  if (!exam || !outline) notFound();
  const copy = COPY[id];
  const total = outline.total_minutes ?? outline.sections.reduce((n, s) => n + (s.minutes ?? 0), 0);
  const length = `${Math.floor(total / 60)}h ${total % 60}m`;
  const [first, ...rest] = exam.name.split(" ");
  return (
    <SitePage current="/courses">
      <JsonLd data={courseJsonLd(id)} />
      <JsonLd data={breadcrumbJsonLd([{ name: "Home", path: "/" }, { name: "Courses", path: "/courses" }, { name: `${exam.name} course`, path: `/courses/${id}` }])} />
      <PageHero eyebrow="Course · Available now" title={<><span className="text-pulse">{first}</span> {rest.join(" ")}</>}>
        <p>
          {copy.intro} {outline.totals.skills} skills, each with a step-by-step lesson and practice questions, plus full
          mock exams that run like test day.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <PrimaryButton href={`/sign-up?course=${id}`}>Start {exam.short} free</PrimaryButton>
          <SecondaryButton href="#skills">See every skill</SecondaryButton>
        </div>
      </PageHero>

      <section className="band-dark px-4 pb-16 sm:px-6">
        <ul className="mx-auto grid max-w-5xl grid-cols-2 gap-3 md:grid-cols-4">
          <Stat value={String(outline.totals.skills)} label="skills covered" />
          <Stat value={String(outline.totals.lessons)} label="lessons" />
          <Stat value={String(outline.sections.length)} label="sections" />
          <Stat value={length} label="full timed mocks" />
        </ul>
      </section>

      <section id="format" className="band-cream scroll-mt-20 px-4 py-20 sm:px-6 md:py-28" aria-labelledby="format-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="format-title" eyebrow="The test">How the {exam.short} works</SectionTitle>
          <p className="mx-auto mt-6 max-w-2xl text-center text-heading">
            {copy.format} About {Math.floor(total / 60)} hour{Math.floor(total / 60) === 1 ? "" : "s"} {total % 60} minutes of testing. Scored {exam.score_label}.
          </p>
          <div className={`mt-12 grid gap-4 ${outline.sections.length === 3 ? "md:grid-cols-3" : "md:grid-cols-2"}`}>
            {outline.sections.map((s) => (
              <article key={s.id} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="font-display text-3xl leading-[0.9]">{sectionName(s.id)}</h3>
                <ul className="mt-6 grid grid-cols-2 gap-2 text-center">
                  <MiniStat icon={<Clock />} value={`${s.minutes} min`} label="in total" />
                  <MiniStat icon={<ListChecks />} value={s.questions ? String(s.questions) : "1"} label={s.questions ? "questions" : "essay task"} />
                </ul>
                <p className="mt-6 text-muted-foreground">Covers {s.domains.map((d) => d.name).join(", ")}.</p>
              </article>
            ))}
          </div>
          <ul className="mt-6 grid gap-3 md:grid-cols-3">
            {copy.facts.map((f) => (
              <li key={f.title} className="rounded-[var(--radius-lg)] bg-[#141414] p-6 text-[#e9e5dc]">
                <span aria-hidden className="grid size-11 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-5">{f.icon}</span>
                <p className="mt-4 font-display text-2xl leading-[0.95] text-[#fdf9f0]">{f.title}</p>
                <p className="mt-2 text-sm leading-relaxed">{f.body}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section id="skills" className="band-dark scroll-mt-20 px-4 py-20 sm:px-6 md:py-28" aria-labelledby="skills-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="skills-title" eyebrow="What you learn">Every skill, one lesson each</SectionTitle>
          <p className="mx-auto mt-6 max-w-2xl text-center text-foreground">
            Each lesson teaches one skill with worked examples you reveal a step at a time. Its practice sets sit right
            next to it, with an explanation after every answer.
          </p>
          {outline.sections.map((s) => (
            <div key={s.id} className="mt-14">
              <h3 className="font-display text-3xl uppercase leading-[0.9] tracking-[-0.02em] md:text-5xl">{sectionName(s.id)}</h3>
              <div className="mt-6 grid gap-4 lg:grid-cols-2">
                {s.domains.map((d) => (
                  <article key={d.name} className="rounded-[var(--radius-lg)] bg-card p-6">
                    <h4 className="eyebrow text-heading">{d.name}</h4>
                    <ul className="mt-4 flex flex-col divide-y divide-hairline">
                      {d.skills.map((k) => (
                        <li key={k.id} className="py-3">
                          <p className="font-medium text-heading">{k.lesson?.title ?? k.name}</p>
                          <p className="mt-1 text-sm text-muted-foreground">{k.lesson?.summary ?? k.description}</p>
                          <p className="mt-1.5 flex flex-wrap gap-x-3 text-xs font-medium text-foreground">
                            {k.lesson && <span className="inline-flex items-center gap-1"><BookOpen aria-hidden className="size-3.5" /> {k.lesson.minutes} min lesson</span>}
                            {s.questions ? <span>Practice sets</span> : <span>Essay prompts</span>}
                          </p>
                        </li>
                      ))}
                    </ul>
                  </article>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="band-dark px-4 pt-4 text-center text-sm text-muted-foreground sm:px-6">
        <p className="mx-auto max-w-2xl">
          All questions and lessons are written by Examutor. None are copied from the test maker&apos;s material. Mock
          results are Examutor estimates, not official {exam.short} scores. {exam.disclaimer}
        </p>
      </section>
      <GuidesBand posts={postsFor(id as BlogExam)} title={`${exam.short} study guides`} />
      <ClosingCta title="Start with a free check" />
    </SitePage>
  );
}

function Stat({ value, label }: { value: string; label: string }) {
  return (
    <li className="rounded-[var(--radius-lg)] bg-card p-5 text-center">
      <span className="block font-display text-4xl text-heading md:text-5xl">{value}</span>
      <span className="mt-1 block text-sm text-muted-foreground">{label}</span>
    </li>
  );
}

function MiniStat({ icon, value, label }: { icon: React.ReactNode; value: string; label: string }) {
  return (
    <li className="rounded-[var(--radius-md)] bg-card p-3">
      <span aria-hidden className="mx-auto mb-1 grid place-items-center text-primary [&>svg]:size-5">{icon}</span>
      <span className="block font-display text-xl text-heading">{value}</span>
      <span className="block text-xs text-muted-foreground">{label}</span>
    </li>
  );
}
