import type { Metadata } from "next";
import { BookOpen, Calculator, Clock, Layers, PlayCircle, Route } from "lucide-react";
import { catalogue } from "@/lib/catalogue";
import { JsonLd } from "@/components/json-ld";
import { SITE_NAME, SITE_URL } from "@/lib/site";
import { ClosingCta, PageHero, PrimaryButton, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = {
  title: "Digital SAT course",
  alternates: { canonical: "/courses/sat" },
  description: "Every Digital SAT skill with a lesson, short videos, practice questions and timed mock exams.",
};

const mins = (s: number) => `${Math.round(s / 60)} min`;

// Signed-out course page: the test format and the full skill outline, from lib/catalogue.json.
export default function SatCourse() {
  const { sections, totals, orientation } = catalogue;
  const total = sections.reduce((n, s) => n + s.minutes, 0);
  return (
    <SitePage current="/courses">
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "Course",
          name: "Digital SAT preparation",
          description: `${totals.skills} skills, each with a lesson, short videos and practice questions, plus timed mock exams. Independent practice; not affiliated with or endorsed by the College Board.`,
          url: `${SITE_URL}/courses/sat`,
          provider: { "@type": "EducationalOrganization", name: SITE_NAME, url: SITE_URL },
          isAccessibleForFree: true,
          inLanguage: "en",
          educationalLevel: "High school",
        }}
      />
      <PageHero eyebrow="Course · Available now" title={<>Digital <span className="text-pulse">SAT</span></>}>
        <p>
          The whole test, skill by skill. {totals.skills} skills, each with a step-by-step lesson, short animated
          videos and practice questions, plus full mock exams that run like test day.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <PrimaryButton href="/sign-up">Start free</PrimaryButton>
          <SecondaryButton href="#skills">See every skill</SecondaryButton>
        </div>
      </PageHero>

      <section className="band-dark px-4 pb-16 sm:px-6">
        <ul className="mx-auto grid max-w-5xl grid-cols-2 gap-3 md:grid-cols-4">
          <Stat value={String(totals.skills)} label="skills covered" />
          <Stat value={String(totals.lessons)} label="lessons" />
          <Stat value={`${totals.videos}`} label="short videos" />
          <Stat value={`${Math.floor(total / 60)}h ${total % 60}m`} label="full timed mocks" />
        </ul>
      </section>

      {/* The test format. */}
      <section id="format" className="band-cream scroll-mt-20 px-4 py-20 sm:px-6 md:py-28" aria-labelledby="format-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="format-title" eyebrow="The test">How the Digital SAT works</SectionTitle>
          <p className="mx-auto mt-6 max-w-2xl text-center text-heading">
            Two sections, each split into two modules. How you do in the first module decides how hard the second one is.
            About {Math.floor(total / 60)} hours {total % 60} minutes of testing, with a 10-minute break between the sections.
          </p>
          <div className="mt-12 grid gap-4 md:grid-cols-2">
            {sections.map((s) => (
              <article key={s.id} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="font-display text-4xl leading-[0.9]">{s.name}</h3>
                <ul className="mt-6 grid grid-cols-3 gap-2 text-center">
                  <MiniStat icon={<Clock />} value={`${s.minutes} min`} label="in total" />
                  <MiniStat icon={<Layers />} value={String(s.modules)} label="modules" />
                  <MiniStat icon={<BookOpen />} value={String(s.questions)} label="questions" />
                </ul>
                <p className="mt-6 text-muted-foreground">Covers {s.domains.map((d) => d.name).join(", ")}.</p>
              </article>
            ))}
          </div>
          <ul className="mt-6 grid gap-3 md:grid-cols-3">
            <Fact icon={<Route />} title="Adaptive modules">
              Our mocks use the same two-stage idea, so you practise under the same pressure.
            </Fact>
            <Fact icon={<Calculator />} title="Calculator built in">
              A calculator and a formula list are on screen for the whole Math section, as on test day.
            </Fact>
            <Fact icon={<Clock />} title="A fair clock">
              Our server keeps the time, so a slow phone or a closed tab never steals or adds minutes.
            </Fact>
          </ul>
        </div>
      </section>

      {/* Every skill, grouped by section and domain. */}
      <section id="skills" className="band-dark scroll-mt-20 px-4 py-20 sm:px-6 md:py-28" aria-labelledby="skills-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="skills-title" eyebrow="What you learn">Every skill, one lesson each</SectionTitle>
          <p className="mx-auto mt-6 max-w-2xl text-center text-foreground">
            Each lesson teaches one skill with worked examples you reveal a step at a time and real questions to try
            along the way. Its videos and practice sets sit right next to it.
          </p>
          {sections.map((s) => (
            <div key={s.id} className="mt-14">
              <h3 className="font-display text-3xl uppercase leading-[0.9] tracking-[-0.02em] md:text-5xl">{s.name}</h3>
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
                            {k.lesson && <span>{k.lesson.minutes} min lesson</span>}
                            {k.videos > 0 && <span>{k.videos} videos</span>}
                            <span>Practice sets</span>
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

      {/* Orientation videos. */}
      <section className="band-lilac px-4 py-20 sm:px-6 md:py-28" aria-labelledby="start-title">
        <div className="mx-auto max-w-4xl">
          <SectionTitle id="start-title" eyebrow="Before you begin">Getting started</SectionTitle>
          <p className="mx-auto mt-6 max-w-xl text-center text-heading">
            Five short videos on how the test works, the tools you get, pacing and how to learn from mistakes.
          </p>
          <ol className="mt-10 grid gap-3">
            {orientation.map((v, i) => (
              <li key={v.title} className="flex items-center gap-4 rounded-full bg-[#141414] px-5 py-3 text-[#fdf9f0]">
                <PlayCircle aria-hidden className="size-6 shrink-0 text-primary" />
                <span className="flex-1 font-medium">{i + 1}. {v.title}</span>
                <span className="text-sm text-[#aaa59b]">{mins(v.seconds)}</span>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="band-dark px-4 pt-16 text-center text-sm text-muted-foreground sm:px-6">
        <p className="mx-auto max-w-2xl">
          All questions and lessons are written by Examutor and reviewed by people. None are copied from College Board
          material. Mock results are Examutor estimates, not official SAT scores.
        </p>
      </section>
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

function Fact({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <li className="rounded-[var(--radius-lg)] bg-[#141414] p-6 text-[#e9e5dc]">
      <span aria-hidden className="grid size-11 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-5">{icon}</span>
      <p className="mt-4 font-display text-2xl leading-[0.95] text-[#fdf9f0]">{title}</p>
      <p className="mt-2 text-sm leading-relaxed">{children}</p>
    </li>
  );
}
