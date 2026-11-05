import type { ReactNode } from "react";
import { IconTiles } from "@/components/icon-tiles";
import { LandingPreview } from "@/components/landing-preview";
import { PrimaryButton, SecondaryButton, SectionTitle, SiteFooter, SiteHeader, SiteTabBar } from "@/components/marketing";
import { AddOnRows, PackageCards } from "@/components/packages";
import { loadPackages } from "@/lib/packages";
import {
  BookOpen,
  Brain,
  CalendarCheck,
  ChartLine,
  Check,
  ArrowRight,
  ChevronDown,
  ClipboardCheck,
  GraduationCap,
  Laptop,
  Layers,
  PlayCircle,
  Repeat,
  Smartphone,
  Sparkles,
  Tablet,
  Timer,
  Users,
} from "lucide-react";
import { exams as catalogueExams } from "@/lib/catalogue";

// Signed-out landing page. Leads with the testing and tuition offer (tests, lessons, tutor, plans,
// progress); the SAT is the first exam we cover, not the whole pitch. Copy is draft for review
// (docs/product/DESIGN_SYSTEM.md section 6.1). Keep the College Board disclaimers (CLAUDE.md invariant 9).

const offers: { icon: ReactNode; title: string; cost: "Free" | "Plan" | "Add-on"; body: string; points: string[]; tone?: "default" | "accent" | "outline" }[] = [
  {
    icon: <ClipboardCheck />,
    title: "Practice tests",
    cost: "Free",
    body: "Thousands of original questions, sorted by skill and difficulty. Short sets for your phone, longer ones when you have time.",
    points: ["An explanation for every question", "Highlighter, line reader and formula sheet"],
  },
  {
    icon: <Timer />,
    title: "Full mock exams",
    cost: "Free",
    tone: "accent",
    body: "Timed, adaptive mock tests that run like test day, with a break, a calculator and a results breakdown at the end.",
    points: ["Server-timed, so the clock is fair", "Shows what to fix next"],
  },
  {
    icon: <PlayCircle />,
    title: "Lessons and videos",
    cost: "Free",
    body: "Step-by-step lessons for every skill and 100+ short animated videos, each followed by a practice set.",
    points: ["Reveal one step at a time", "Watch on any device"],
  },
  {
    icon: <Brain />,
    title: "AI tutor",
    cost: "Add-on",
    tone: "outline",
    body: "Stuck? Ask why. The tutor gives hints and walks you through reviewed explanations. It never decides your answers or scores.",
    points: ["Ask inside any lesson", "Hints before answers"],
  },
  {
    icon: <CalendarCheck />,
    title: "Study plans",
    cost: "Plan",
    body: "A day-by-day plan to your test date that says what to watch, read and practise today, and re-plans when you miss a day.",
    points: ["30-day, 3-month or 6-month courses", "Weekly check-ins"],
  },
  {
    icon: <ChartLine />,
    title: "Progress tracking",
    cost: "Free",
    body: "A skill map that shows what you have mastered, streaks that forgive a missed day, and flashcards made from your mistakes.",
    points: ["Spot your common traps", "A parent dashboard for each child"],
  },
];

const loop = [
  { icon: <ClipboardCheck />, title: "Test", body: "A free starting check finds what you know and what you don't, skill by skill." },
  { icon: <BookOpen />, title: "Learn", body: "Lessons, videos and the tutor teach the exact skills holding you back." },
  { icon: <Layers />, title: "Practise", body: "Targeted sets and flashcards lock it in, a few minutes a day." },
  { icon: <Repeat />, title: "Re-test", body: "Mock exams show your progress and point to the next thing to fix." },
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

const faqs = [
  {
    q: "What is Examutor?",
    a: "An online testing and tuition service. You take practice tests and mock exams, learn from lessons, videos and a tutor, and follow a plan that adapts to your results. Our first course is for the Digital SAT.",
  },
  {
    q: "What can I use for free?",
    a: "Signing up is free and includes the starting check, practice questions, lessons and videos, so you can see how it works before choosing a study plan.",
  },
  {
    q: "How much do study plans cost?",
    a: "Signing up and learning are free. Study plans are one payment, never a subscription: Sprint (30 days), Prep (3 months) and Mastery (6 months). See Packages for prices. A guardian pays for students aged 13 to 17.",
  },
  {
    q: "Can I follow my child's progress?",
    a: "Yes. Sign up as a parent, add each child and confirm by email. Your family dashboard shows each child's streak, skills and study plan, and you choose settings such as the AI tutor for each one.",
  },
  {
    q: "Is this the official SAT?",
    a: "No. Examutor is an independent practice service and is not affiliated with or endorsed by the College Board. Our mock results are Examutor estimates, not official scores.",
  },
  {
    q: "Who writes the questions and lessons?",
    a: "Every question and lesson is original and reviewed by people before it reaches you. Answer keys and scores are set by our own checked rules, never by AI.",
  },
  {
    q: "Can I use it on my phone?",
    a: "Yes. Practice, lessons, your plan and your progress are built for phones first. Full mocks run best on a laptop or tablet, just like test day.",
  },
];

export default async function Home() {
  const packages = await loadPackages();
  return (
    <div className="relative overflow-x-clip">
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

        {/* Band 2, cream: everything that's on offer. */}
        <section id="offer" className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="offer-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="offer-title" eyebrow="What you get">
              Testing and tuition in one place
            </SectionTitle>
            <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {offers.map((o) => (
                <BentoCard key={o.title} icon={o.icon} title={o.title} tone={o.tone} cost={o.cost}>
                  {o.body}
                  <span className="mt-4 grid gap-1.5">
                    {o.points.map((p) => (
                      <span key={p} className="flex items-start gap-2 text-sm">
                        <Check aria-hidden className="mt-0.5 size-4 shrink-0" strokeWidth={2.5} />
                        {p}
                      </span>
                    ))}
                  </span>
                </BentoCard>
              ))}
            </div>
            <div className="mt-10 flex flex-wrap justify-center gap-3">
              <SecondaryButton href="/courses">See our courses</SecondaryButton>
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

        {/* Band 4, dark (card row): how testing and tuition work together. */}
        <section id="how" className="band-dark border-t border-hairline px-4 py-20 sm:px-6 md:py-28" aria-labelledby="how-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="how-title" eyebrow="How it works">
              Test, learn, repeat
            </SectionTitle>
            <ol className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {loop.map((s, i) => (
                <li key={s.title} className="rounded-[var(--radius-lg)] bg-card p-6">
                  <span className="flex items-center gap-3">
                    <span className="grid size-12 shrink-0 place-items-center rounded-full bg-primary font-display text-xl text-primary-foreground">
                      {i + 1}
                    </span>
                    <span aria-hidden className="text-primary [&>svg]:size-6 [&>svg]:stroke-[1.75]">{s.icon}</span>
                  </span>
                  <span className="mt-5 block font-display text-2xl leading-[0.95] text-heading">{s.title}</span>
                  <span className="mt-2 block text-muted-foreground">{s.body}</span>
                </li>
              ))}
            </ol>
            <div className="mt-12 grid gap-3 sm:grid-cols-3">
              <DeviceChip icon={<Smartphone />} label="Phone" note="Practice and lessons on the go" />
              <DeviceChip icon={<Tablet />} label="Tablet" note="Practice, videos and full mocks" />
              <DeviceChip icon={<Laptop />} label="Laptop" note="Test-day mock experience" />
            </div>
            <div className="mt-10 flex justify-center">
              <SecondaryButton href="/how-it-works">More on how it works</SecondaryButton>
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

        {/* Band 5, dark: packages with prices, as on Mock Test Room's home page. */}
        <section id="packages" className="band-dark border-t border-hairline px-4 py-20 sm:px-6 md:py-28" aria-labelledby="packages-title">
          <div className="mx-auto max-w-6xl">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <h2 id="packages-title" className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
                Packages
              </h2>
              <p className="eyebrow rounded-full border-2 border-hairline px-4 py-2 text-muted-foreground">One payment · never a subscription</p>
            </div>
            <p className="mt-5 max-w-xl text-foreground">
              Start free. When you want a coach, pick a plan by how long you have until your test.
            </p>
            <div className="mt-10">
              <PackageCards packages={packages} />
            </div>
            <div className="mt-8">
              <AddOnRows packages={packages.filter((p) => p.id === "ai_month")} />
            </div>
            <div className="mt-10 flex flex-wrap justify-center gap-3">
              <SecondaryButton href="/packages">All packages, add-ons and codes</SecondaryButton>
            </div>
          </div>
        </section>

        {/* Band 6, orange: FAQ as dark question pills over cream answer cards. */}
        <section id="faq" className="band-orange px-4 py-20 sm:px-6 md:py-28" aria-labelledby="faq-title">
          <div className="mx-auto max-w-3xl">
            <SectionTitle id="faq-title" eyebrow="You ask, we answer">
              Good to know
            </SectionTitle>
            <div className="mt-10 grid gap-3">
              {faqs.map((f, i) => (
                <details key={f.q} open={i === 0} className="group [&_summary::-webkit-details-marker]:hidden">
                  <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
                    {f.q}
                    <ChevronDown aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-180" strokeWidth={2} />
                  </summary>
                  <p className="mt-2 rounded-[28px] bg-card p-6 text-heading">{f.a}</p>
                </details>
              ))}
            </div>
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

function BentoCard({
  title,
  icon,
  children,
  cost,
  className = "",
  tone = "default",
}: {
  title: string;
  icon: ReactNode;
  children: ReactNode;
  cost: string;
  className?: string;
  tone?: "default" | "accent" | "outline";
}) {
  // One yellow accent card per grid at most; "outline" is a yellow hairline for a second highlight.
  const tones = {
    default: "band-dark",
    accent: "band-orange",
    outline: "band-lilac",
  };
  const body = "text-foreground";
  return (
    <article className={`rounded-[var(--radius-lg)] p-6 md:p-8 ${tones[tone]} ${className}`}>
      <span
        aria-hidden
        className={`grid size-12 place-items-center rounded-full [&>svg]:size-6 [&>svg]:stroke-[2.25] ${
          tone === "default" ? "bg-primary text-primary-foreground" : "bg-[#141414] text-[#fdf9f0]"
        }`}
      >
        {icon}
      </span>
      <span className="float-right eyebrow rounded-full border-2 border-current px-3 py-1 text-[0.7rem]">{cost}</span>
      <h3 className="mt-8 font-display text-3xl leading-[0.9] md:text-[2.25rem]">{title}</h3>
      <p className={`mt-2 leading-relaxed ${body}`}>{children}</p>
    </article>
  );
}

function DeviceChip({ icon, label, note }: { icon: ReactNode; label: string; note: string }) {
  return (
    <span className="flex items-center gap-3 rounded-full border-2 border-hairline px-5 py-3 text-foreground">
      <span aria-hidden className="text-primary [&>svg]:size-6 [&>svg]:stroke-[1.5]">
        {icon}
      </span>
      <span className="grid">
        <span className="font-medium text-heading">{label}</span>
        <span className="text-sm text-muted-foreground">{note}</span>
      </span>
    </span>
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
