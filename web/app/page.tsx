import type { ReactNode } from "react";
import { IconTiles } from "@/components/icon-tiles";
import { LandingPreview } from "@/components/landing-preview";
import { MobileCtaBar, PrimaryButton, SecondaryButton, SectionTitle, SiteFooter, SiteHeader } from "@/components/marketing";
import {
  BookOpen,
  Brain,
  CalendarCheck,
  ChartLine,
  Check,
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

const offers: { icon: ReactNode; title: string; body: string; points: string[]; tone?: "default" | "accent" | "outline" }[] = [
  {
    icon: <ClipboardCheck />,
    title: "Practice tests",
    body: "Thousands of original questions, sorted by skill and difficulty. Short sets for your phone, longer ones when you have time.",
    points: ["An explanation for every question", "Highlighter, line reader and formula sheet"],
  },
  {
    icon: <Timer />,
    title: "Full mock exams",
    tone: "accent",
    body: "Timed, adaptive mock tests that run like test day, with a break, a calculator and a results breakdown at the end.",
    points: ["Server-timed, so the clock is fair", "Shows what to fix next"],
  },
  {
    icon: <PlayCircle />,
    title: "Lessons and videos",
    body: "Step-by-step lessons for every skill and 100+ short animated videos, each followed by a practice set.",
    points: ["Reveal one step at a time", "Watch on any device"],
  },
  {
    icon: <Brain />,
    title: "AI tutor",
    tone: "outline",
    body: "Stuck? Ask why. The tutor gives hints and walks you through reviewed explanations. It never decides your answers or scores.",
    points: ["Ask inside any lesson", "Hints before answers"],
  },
  {
    icon: <CalendarCheck />,
    title: "Study plans",
    body: "A day-by-day plan to your test date that says what to watch, read and practise today, and re-plans when you miss a day.",
    points: ["30-day, 3-month or 6-month courses", "Weekly check-ins"],
  },
  {
    icon: <ChartLine />,
    title: "Progress tracking",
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

const plans = [
  { name: "Sprint", length: "30 days", body: "A crash course for a test date that is close. Daily sessions, two mocks, focus on the biggest gaps." },
  { name: "Prep", length: "3 months", body: "The balanced course: every skill taught, practised and re-tested, with regular full mocks." },
  { name: "Mastery", length: "6 months", body: "Detailed lessons with exercises between them, for students who want to build from the ground up." },
];

// Exams come from content/exams.json through the catalogue, so a new live course shows up here.
const exams = [
  ...catalogueExams.map((e) => ({ name: e.name, status: e.status === "live" ? "Available now" : "Coming later" })),
  { name: "More exams", status: "Coming later" },
];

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
    a: "Prices for the Sprint, Prep and Mastery plans will be announced before launch. A guardian pays for students aged 13 to 17.",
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

export default function Home() {
  return (
    <div className="relative overflow-x-clip">
      <SiteHeader current="/" />

      <main className="pb-24 md:pb-0">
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
          <p className="mx-auto mt-8 max-w-[36rem] text-base leading-relaxed text-foreground md:text-lg">
            Practice tests and full mock exams that show exactly where you stand, plus lessons, videos and a
            personal tutor that teach you the rest. One place, one plan, on any device.
          </p>
          <div className="mt-8 hidden flex-wrap justify-center gap-3 md:flex">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
            <SecondaryButton href="#look-inside">Look inside</SecondaryButton>
          </div>
          <ul className="mt-8 flex flex-wrap justify-center gap-2" aria-label="Exams we cover">
            {exams.map((e) => (
              <li key={e.name} className="rounded-full border-2 border-hairline px-4 py-2 text-sm text-foreground">
                <span className="font-medium text-heading">{e.name}</span> · {e.status}
              </li>
            ))}
          </ul>
          <IconTiles className="mt-14 md:mt-20" />
        </section>

        {/* Band 2, cream: everything that's on offer. */}
        <section id="offer" className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="offer-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="offer-title" eyebrow="What you get">
              Testing and tuition in one place
            </SectionTitle>
            <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {offers.map((o) => (
                <BentoCard key={o.title} icon={o.icon} title={o.title} tone={o.tone}>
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

        {/* Band 5, lilac: study plans (prices not decided, so none shown). */}
        <section id="plans" className="band-lilac px-4 py-20 sm:px-6 md:py-28" aria-labelledby="plans-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="plans-title" eyebrow="Study plans">
              A course that fits your date
            </SectionTitle>
            <p className="mx-auto mt-6 max-w-xl text-center text-heading">
              Start free. When you are ready, pick a guided plan by how long you have until your test.
            </p>
            <div className="mt-12 grid gap-4 md:grid-cols-3">
              {plans.map((p) => (
                <article key={p.name} className="flex flex-col rounded-[var(--radius-lg)] bg-[#141414] p-6 text-[#e9e5dc] md:p-8">
                  <span className="eyebrow text-[#aaa59b]">{p.length}</span>
                  <h3 className="mt-3 font-display text-4xl leading-[0.9] text-[#fdf9f0]">{p.name}</h3>
                  <p className="mt-3 flex-1 leading-relaxed">{p.body}</p>
                  <p className="mt-6 rounded-full border-2 border-[#3a3a3a] px-4 py-2 text-center text-sm">Price announced at launch</p>
                </article>
              ))}
            </div>
            <div className="mt-10 flex justify-center">
              <a href="/plans" className="inline-flex min-h-12 items-center justify-center rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
                Compare plans and what is free
              </a>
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

      <MobileCtaBar />
    </div>
  );
}

function BentoCard({
  title,
  icon,
  children,
  className = "",
  tone = "default",
}: {
  title: string;
  icon: ReactNode;
  children: ReactNode;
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
