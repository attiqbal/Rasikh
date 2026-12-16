import type { Metadata } from "next";
import type { ReactNode } from "react";
import { ArrowRight, BookOpen, ClipboardCheck, GraduationCap, Layers, Repeat, Sparkles, Users } from "lucide-react";
import { IconTiles } from "@/components/icon-tiles";
import { JsonLd } from "@/components/json-ld";
import { SendSignedInHome } from "@/components/returning-visitor";
import { LandingPreview } from "@/components/landing-preview";
import { PrimaryButton, SecondaryButton, SectionTitle, SiteFooter, SiteHeader, SiteTabBar } from "@/components/marketing";
import { exams as catalogueExams } from "@/lib/catalogue";
import { SITE_DESCRIPTION, SITE_NAME, SITE_TAGLINE, pageMeta, siteJsonLd } from "@/lib/site";

// Signed-out home page. Short on purpose: it says what Examutor is and routes to the page that has
// the detail (Atif, 2026-11-05). Hero, Pick your course, one merged "What you get + How it works"
// strip, the free try-out, the two ways in. Prices live on /packages and the FAQ on /how-it-works.
// Copy is draft for review (docs/product/DESIGN_SYSTEM.md section 6.1). Keep the College Board
// disclaimers (CLAUDE.md invariant 9).

const HOME_TITLE = `${SITE_NAME}: SAT, GRE and GMAT practice tests and mock exams`;
// Search results show about 155 characters, so the page description is shorter than SITE_DESCRIPTION.
const HOME_DESCRIPTION = "Free SAT, GRE and GMAT practice tests, timed mock exams, lessons, short videos and a tutor, with a study plan that adapts to your results.";
const home = pageMeta("/", HOME_TITLE, HOME_DESCRIPTION);
export const metadata: Metadata = {
  ...home,
  // The home page's title stands alone, without the " | Examutor" template.
  title: { absolute: HOME_TITLE },
  openGraph: { ...home.openGraph, title: HOME_TITLE },
  twitter: { ...home.twitter, title: HOME_TITLE },
};

type Tool = { name: string; tag?: "Plan" | "Add-on" };

// What you get, in the order you use it. Every tool is free unless tagged.
const steps: { icon: ReactNode; label: string; title: string; body: string; tools: Tool[]; href: string; link: string }[] = [
  {
    icon: <ClipboardCheck />,
    label: "Test",
    title: "Find your gaps",
    body: "A quick starting check, then full mocks timed like test day. You see where you stand, skill by skill.",
    tools: [{ name: "Starting check" }, { name: "Practice tests" }, { name: "Full mock exams" }],
    href: "/courses/sat#format",
    link: "The test format",
  },
  {
    icon: <BookOpen />,
    label: "Learn",
    title: "Get why, not just what",
    body: "A short lesson on the exact skill you missed, with a few minutes of video for SAT skills. Stuck? Ask the tutor.",
    tools: [{ name: "Lessons" }, { name: "Videos" }, { name: "Built-in tutor" }, { name: "AI tutor", tag: "Add-on" }],
    href: "/courses/sat#skills",
    link: "Every skill and lesson",
  },
  {
    icon: <Layers />,
    label: "Practise",
    title: "Make it stick",
    body: "Ten-question sets on your phone, an explanation after every answer, and flashcards made from your mistakes.",
    tools: [{ name: "Practice sets" }, { name: "Flashcards" }, { name: "Spot the trap" }],
    href: "/how-it-works",
    link: "How practice works",
  },
  {
    icon: <Repeat />,
    label: "Re-test",
    title: "Watch it move",
    body: "Your skill map shows what moved. A study plan puts the whole loop on a calendar to your test date.",
    tools: [{ name: "Skill map" }, { name: "Streaks" }, { name: "Study plan", tag: "Plan" }],
    href: "/packages",
    link: "What a plan adds",
  },
];

// Courses come from content/exams.json through the catalogue, so a new live course shows up here.
const courses = catalogueExams;

const audiences = [
  {
    icon: <GraduationCap />,
    title: "I'm studying",
    body: "Your own account. Lessons, practice and mocks, on any device.",
    href: "/sign-up?as=learner",
    cta: "Start as a learner",
  },
  {
    icon: <Users />,
    title: "I'm a parent",
    body: "Add each child (13 or older) and see their week, skills and plan on one dashboard.",
    href: "/sign-up?as=parent",
    cta: "Start as a parent",
  },
];

export default function Home() {
  return (
    <div className="relative overflow-x-clip">
      <JsonLd data={siteJsonLd()} />
      <SendSignedInHome />
      <SiteHeader current="/" />

      <main id="main">
        {/* Hero: what this is, in one line, and the two ways to start. */}
        <section className="band-dark -mt-20 px-4 pb-16 pt-32 text-center sm:px-6 md:pb-24 md:pt-40" aria-labelledby="hero-title">
          <p className="eyebrow inline-flex items-center gap-2 rounded-full border-2 border-primary px-4 py-2 text-heading">
            <Sparkles aria-hidden className="size-4 text-primary" strokeWidth={2} />
            Online testing and tuition
          </p>
          {/* The page's one lime keyword. */}
          <h1 id="hero-title" className="mx-auto mt-8 max-w-6xl font-display text-[3.2rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[6rem] lg:text-[8.5rem]">
            Test. Learn. <span className="text-pulse">Improve.</span>
          </h1>
          <p className="mx-auto mt-8 max-w-[34rem] text-lg leading-relaxed text-foreground md:text-xl">
            Mock exams that feel like test day, then lessons, videos and a tutor for whatever they show you.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
            <SecondaryButton href="#look-inside">Try a question</SecondaryButton>
          </div>
          <p className="eyebrow mt-5 text-muted-foreground">Free to start · No card needed</p>
          <p className="mx-auto mt-3 max-w-md text-sm text-muted-foreground">
            Aged 13 to 17? A parent or guardian signs you up and gives consent, then you get your own sign-in.{" "}
            <a href="/sign-up?ask=parent" className="font-medium text-heading underline underline-offset-4">Here is how</a>.
          </p>
          <IconTiles className="mt-12 md:mt-16" />
        </section>

        {/* Pick your course: one card per exam, with its score scale. */}
        <section id="courses" className="band-dark scroll-mt-20 border-t border-hairline px-4 py-16 sm:px-6 md:py-24" aria-labelledby="courses-title">
          <div className="mx-auto max-w-6xl">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <h2 id="courses-title" className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
                Pick your course
              </h2>
              <p className="max-w-xs text-muted-foreground">Built to follow the real test's sections and timing.</p>
            </div>
            <ul className="mt-10 grid gap-4 md:grid-cols-2">
              {courses.map((c) => (
                <li key={c.id}>
                  <CourseCard name={c.name} short={c.short} tagline={c.tagline} scale={c.score_label} live={c.status === "live"} href={`/courses/${c.id}`} />
                </li>
              ))}
              <li>
                <CourseCard name="More exams" short="Next" tagline="New courses are added one at a time, once each is ready." scale="" live={false} href="/courses" />
              </li>
            </ul>
          </div>
        </section>

        {/* What you get and how it works, merged: four steps, each naming its tools and its page. */}
        <section id="how" className="band-cream scroll-mt-20 px-4 py-16 sm:px-6 md:py-24" aria-labelledby="how-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="how-title" eyebrow="What you get · How it works">
              Test. Learn. Practise. Re-test.
            </SectionTitle>
            <ol className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((s, i) => (
                <li key={s.label} className="band-dark flex flex-col rounded-[var(--radius-lg)] p-6">
                  <span className="flex items-center gap-3">
                    <span className="grid size-11 shrink-0 place-items-center rounded-full bg-primary font-display text-lg text-primary-foreground">{i + 1}</span>
                    <span className="eyebrow text-heading">{s.label}</span>
                    <span aria-hidden className="ms-auto text-primary [&>svg]:size-6 [&>svg]:stroke-[1.75]">{s.icon}</span>
                  </span>
                  <h3 className="mt-5 font-display text-3xl leading-[0.95] text-heading">{s.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-foreground">{s.body}</p>
                  <ul className="mt-5 flex flex-wrap gap-1.5" aria-label={`${s.label}: what you get`}>
                    {s.tools.map((t) => (
                      <li key={t.name} className="rounded-full border-2 border-hairline px-3 py-1 text-xs text-heading">
                        {t.name}
                        {t.tag && <span className="ms-1.5 font-semibold text-primary">{t.tag}</span>}
                      </li>
                    ))}
                  </ul>
                  <a href={s.href} className="mt-auto inline-flex min-h-11 items-center gap-1.5 pt-5 text-sm font-medium text-heading underline-offset-4 hover:underline">
                    {s.link} <ArrowRight aria-hidden className="size-4" />
                  </a>
                </li>
              ))}
            </ol>
            <p className="mx-auto mt-8 max-w-2xl text-center text-sm text-heading">
              Everything is free except where it says <b>Plan</b> or <b>Add-on</b>. Built for your phone; full mocks run best on a laptop or tablet.
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <a href="/how-it-works" className="inline-flex min-h-12 items-center justify-center rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
                How it works in detail
              </a>
              <a href="/packages" className="inline-flex min-h-12 items-center justify-center rounded-full border-2 border-[#141414] px-6 font-medium text-[#141414]">
                Free vs plans
              </a>
            </div>
          </div>
        </section>

        {/* Try sample screens without an account. */}
        <section id="look-inside" className="band-dark scroll-mt-20 px-4 py-16 sm:px-6 md:py-24" aria-labelledby="look-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="look-title" eyebrow="No sign-up needed">
              Look inside
            </SectionTitle>
            <p className="mx-auto mt-6 max-w-xl text-center text-foreground">
              Answer a practice question, step through a lesson, and see a mock test and a skill map.
            </p>
            <div className="mt-10">
              <LandingPreview />
            </div>
          </div>
        </section>

        {/* Two ways in, then the closing line. */}
        <section id="start" className="band-dark border-t border-hairline px-4 py-16 sm:px-6 md:py-24" aria-labelledby="start-title">
          <div className="mx-auto max-w-5xl text-center">
            <h2 id="start-title" className="mx-auto max-w-4xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
              Find out where you stand today
            </h2>
            <ul className="mt-10 grid gap-3 text-start md:grid-cols-2">
              {audiences.map((a) => (
                <li key={a.title}>
                  <a href={a.href} className="group flex h-full items-center gap-4 rounded-[var(--radius-lg)] bg-card p-5 hover:ring-2 hover:ring-primary">
                    <span aria-hidden className="grid size-12 shrink-0 place-items-center rounded-[14px] bg-primary text-primary-foreground [&>svg]:size-6">
                      {a.icon}
                    </span>
                    <span className="grid gap-1">
                      <span className="font-display text-2xl leading-[0.95] text-heading">{a.title}</span>
                      <span className="text-sm text-muted-foreground">{a.body}</span>
                      <span className="mt-1 inline-flex items-center gap-1.5 text-sm font-medium text-heading">
                        {a.cta} <ArrowRight aria-hidden className="size-4 transition group-hover:translate-x-0.5 rtl:group-hover:-translate-x-0.5" />
                      </span>
                    </span>
                  </a>
                </li>
              ))}
            </ul>
            <p className="eyebrow mt-8 text-muted-foreground">Free to start · No card needed</p>
          </div>
        </section>
      </main>

      <SiteFooter />

      <SiteTabBar current="/" />
    </div>
  );
}

/** A course card with its score scale drawn as rising bars, like Mock Test Room's test tiles. */
function CourseCard({ name, short, tagline, scale, live, href }: { name: string; short: string; tagline: string; scale: string; live: boolean; href: string }) {
  const bars = [14, 20, 26, 32, 40, 48, 58, 70, 84];
  return (
    <a
      href={href}
      className={`group flex h-full flex-col rounded-[var(--radius-lg)] p-6 transition ${live ? "bg-card hover:ring-2 hover:ring-primary" : "border-2 border-dashed border-hairline"}`}
    >
      <span className="eyebrow w-fit rounded-full border-2 border-hairline px-3 py-1 text-muted-foreground">{live ? scale : "Coming later"}</span>
      <span className="mt-5 font-display text-5xl uppercase leading-[0.85] tracking-[-0.03em] text-heading">{short}</span>
      <span className="mt-2 text-sm text-muted-foreground">{name}</span>
      {live && (
        <span aria-hidden className="mt-6 flex h-20 items-end gap-1.5">
          {bars.map((h, i) => (
            <span key={h} style={{ height: `${h}%` }} className={`flex-1 rounded-md ${i === 6 ? "bg-primary" : "bg-[#4a4844]"}`} />
          ))}
        </span>
      )}
      <span className="mt-5 flex flex-1 items-end justify-between gap-4">
        <span className="text-sm text-foreground">{tagline}</span>
        {live && (
          <span className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground transition group-hover:translate-x-0.5 rtl:group-hover:-translate-x-0.5">
            <ArrowRight aria-hidden className="size-5" />
          </span>
        )}
      </span>
    </a>
  );
}
