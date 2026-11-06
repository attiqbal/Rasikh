import type { ReactNode } from "react";
import { IconTiles } from "@/components/icon-tiles";
import { LandingPreview } from "@/components/landing-preview";
import { PrimaryButton, SecondaryButton, SectionTitle, SiteFooter, SiteHeader, SiteTabBar } from "@/components/marketing";
import {
  BookOpen,
  Check,
  ArrowRight,
  ClipboardCheck,
  GraduationCap,
  Layers,
  Repeat,
  Sparkles,
  Users,
} from "lucide-react";
import { JsonLd } from "@/components/json-ld";
import { exams as catalogueExams } from "@/lib/catalogue";
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL } from "@/lib/site";

// Signed-out landing page. Leads with the testing and tuition offer (tests, lessons, tutor, plans,
// progress); the SAT is the first exam we cover, not the whole pitch. Copy is draft for review
// (docs/product/DESIGN_SYSTEM.md section 6.1). Keep the College Board disclaimers (CLAUDE.md invariant 9).

const steps: {
  icon: ReactNode;
  title: string;
  lead: string;
  items: { label: string; cost: "Free" | "Plan" | "Add-on" }[];
}[] = [
  {
    icon: <ClipboardCheck />,
    title: "Test",
    lead: "Find out where you stand, skill by skill.",
    items: [
      { label: "Starting check", cost: "Free" },
      { label: "Practice questions with explanations", cost: "Free" },
      { label: "Timed, adaptive full mocks", cost: "Free" },
    ],
  },
  {
    icon: <BookOpen />,
    title: "Learn",
    lead: "Fix exactly what the test showed.",
    items: [
      { label: "A lesson for every skill", cost: "Free" },
      { label: "200+ short animated videos", cost: "Free" },
      { label: "Built-in tutor for hints", cost: "Free" },
      { label: "AI tutor for questions", cost: "Add-on" },
    ],
  },
  {
    icon: <Layers />,
    title: "Practise",
    lead: "A few minutes a day locks it in.",
    items: [
      { label: "Flashcards from your mistakes", cost: "Free" },
      { label: "Trap guide and Spot the trap", cost: "Free" },
      { label: "Day-by-day study plan", cost: "Plan" },
    ],
  },
  {
    icon: <Repeat />,
    title: "Re-test",
    lead: "See it working, then fix the next thing.",
    items: [
      { label: "Skill map and streaks", cost: "Free" },
      { label: "Mock results and next steps", cost: "Free" },
      { label: "Parent dashboard", cost: "Free" },
    ],
  },
];

// Courses come from content/exams.json through the catalogue, so a new live course shows up here.
const courses = catalogueExams;

const audiences = [
  {
    icon: <GraduationCap />,
    title: "Studying for yourself",
    body: "Your own account, straight into lessons, practice and mocks. Pick up where you left off on any device.",
    href: "/sign-up?as=learner",
    cta: "Start as a learner",
  },
  {
    icon: <Users />,
    title: "Parents and guardians",
    body: "Add each of your children (13 or older) and see their week, their skills and their plan on one dashboard.",
    href: "/sign-up?as=parent",
    cta: "Start as a parent",
  },
];

export default function Home() {
  return (
    <div className="relative overflow-x-clip">
      <JsonLd
        data={[
          {
            "@context": "https://schema.org",
            "@type": "EducationalOrganization",
            "@id": `${SITE_URL}/#organization`,
            name: SITE_NAME,
            url: SITE_URL,
            description: SITE_DESCRIPTION,
            logo: `${SITE_URL}/icon.svg`,
          },
          {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "@id": `${SITE_URL}/#website`,
            name: SITE_NAME,
            url: SITE_URL,
            description: SITE_DESCRIPTION,
            inLanguage: "en",
            publisher: { "@id": `${SITE_URL}/#organization` },
          },
        ]}
      />
      <SiteHeader current="/" />

      <main>
        {/* Band 1, dark hero: testing and tuition, the icon quintet. */}
        <section className="band-dark -mt-20 px-4 pb-20 pt-36 text-center sm:px-6 md:pb-28 md:pt-44">
          <p className="eyebrow inline-flex items-center gap-2 rounded-full border-2 border-primary px-4 py-2 text-heading">
            <Sparkles aria-hidden className="size-4 text-primary" strokeWidth={2} />
            Online testing and tuition
          </p>
          {/* The page's one lime keyword. */}
          <h1 className="mx-auto mt-8 max-w-6xl font-display text-[3.2rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[6rem] lg:text-[8.5rem]">
            Test. Learn. <span className="text-pulse">Improve.</span>
          </h1>
          <p className="mx-auto mt-8 max-w-[34rem] text-lg leading-relaxed text-foreground md:text-xl">
            Mock exams that run like test day. Lessons and a tutor for everything they show you.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
            <SecondaryButton href="#look-inside">Try a question</SecondaryButton>
          </div>
          <p className="eyebrow mt-5 text-muted-foreground">Free starting check · No card needed</p>
          <IconTiles className="mt-14 md:mt-20" />
        </section>

        {/* Pick your course: one card per exam, with its score scale, as on Mock Test Room. */}
        <section id="courses" className="band-dark border-t border-hairline px-4 py-20 sm:px-6 md:py-24" aria-labelledby="courses-title">
          <div className="mx-auto max-w-6xl">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <h2 id="courses-title" className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
                Pick your course
              </h2>
              <p className="max-w-xs text-muted-foreground">Same sections, timing and question types as the real test.</p>
            </div>
            <ul className="mt-10 grid gap-4 md:grid-cols-2">
              {courses.map((c) => (
                <li key={c.id}>
                  <CourseCard name={c.name} short={c.short} tagline={c.tagline} scale={c.score_label} live={c.status === "live"} href={`/courses/${c.id}`} />
                </li>
              ))}
              <li>
                <CourseCard name="More exams" short="Next" tagline="New courses are added one at a time, after the first is finished." scale="" live={false} href="/courses" />
              </li>
            </ul>
          </div>
        </section>

        {/* Band 2, cream: what you get and how it works, in one short section. */}
        <section id="how" className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="how-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="how-title" eyebrow="What you get · How it works">
              Four steps, one loop
            </SectionTitle>
            <ol className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((st, i) => (
                <li key={st.title} className="flex flex-col rounded-[var(--radius-lg)] bg-card p-6 text-foreground">
                  <span className="flex items-center gap-3">
                    <span className="grid size-12 shrink-0 place-items-center rounded-full bg-primary font-display text-xl text-primary-foreground">{i + 1}</span>
                    <span aria-hidden className="text-primary [&>svg]:size-6 [&>svg]:stroke-[1.75]">{st.icon}</span>
                  </span>
                  <h3 className="mt-5 font-display text-2xl leading-[0.95] text-heading">{st.title}</h3>
                  <p className="mt-2 text-muted-foreground">{st.lead}</p>
                  <ul className="mt-4 grid gap-2 text-sm">
                    {st.items.map((it) => (
                      <li key={it.label} className="flex items-start justify-between gap-2">
                        <span className="flex items-start gap-2">
                          <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-primary" strokeWidth={2.5} />
                          {it.label}
                        </span>
                        <span className="eyebrow shrink-0 rounded-full border border-hairline px-2 py-0.5 text-[0.65rem] text-muted-foreground">{it.cost}</span>
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ol>
            <div className="mt-10 flex flex-wrap justify-center gap-3">
              <SecondaryButton href="/how-it-works">How it works</SecondaryButton>
              <SecondaryButton href="/packages">Packages and prices</SecondaryButton>
              <SecondaryButton href="/faq">Questions answered</SecondaryButton>
            </div>
          </div>
        </section>

        {/* Band 3, dark: try sample screens without an account. */}
        <section id="look-inside" className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="look-title">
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

        {/* Band 4b, cream: two ways in, learner or parent. */}
        <section id="who" className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="who-title">
          <div className="mx-auto max-w-5xl">
            <SectionTitle id="who-title" eyebrow="Who it is for">
              For learners and their parents
            </SectionTitle>
            <ul className="mt-12 grid gap-3 md:grid-cols-2">
              {audiences.map((a) => (
                <li key={a.title} className="flex flex-col gap-4 rounded-[var(--radius-lg)] bg-card p-6 text-foreground">
                  <span aria-hidden className="grid size-12 place-items-center rounded-[14px] bg-primary text-primary-foreground [&>svg]:size-6">
                    {a.icon}
                  </span>
                  <span className="font-display text-3xl leading-[0.95] text-heading">{a.title}</span>
                  <span className="text-muted-foreground">{a.body}</span>
                  <a href={a.href} className="mt-auto inline-flex min-h-11 w-fit items-center gap-2 rounded-full border-2 border-primary px-5 font-semibold text-heading hover:bg-primary hover:text-primary-foreground">
                    {a.cta}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Band 7, dark: closing poster. */}
        <section id="start" className="band-dark px-4 py-20 text-center sm:px-6 md:py-32">
          <IconTiles size="md" />
          <h2 className="mx-auto mt-12 max-w-5xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-8xl">
            Find out where you stand today
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-foreground">Free starting check. No card needed.</p>
          <div className="mt-8 flex justify-center">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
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
          <span className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground transition group-hover:translate-x-0.5">
            <ArrowRight aria-hidden className="size-5" />
          </span>
        )}
      </span>
    </a>
  );
}
