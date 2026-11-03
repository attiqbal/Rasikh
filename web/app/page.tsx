import type { ReactNode } from "react";
import { IconTiles } from "@/components/icon-tiles";
import {
  ArrowRight,
  Brain,
  Calculator,
  ChartLine,
  Check,
  ChevronDown,
  Flame,
  Laptop,
  Smartphone,
  Sparkles,
  Tablet,
  Target,
  Timer,
} from "lucide-react";

// Landing page prototype. Copy is placeholder for review (docs/product/DESIGN_SYSTEM.md section 6.1).

const proofPoints = [
  "Built for the Digital SAT format",
  "Adaptive modules",
  "Desmos built in",
  "An explanation for every question",
];

const steps = [
  { title: "Take a 20-minute diagnostic", body: "We find your starting point across every SAT skill." },
  { title: "Get your plan", body: "A daily plan that fits your test date and the hours you actually have." },
  { title: "Practise, then mock", body: "Short sets on your phone, full timed mocks on your laptop or tablet." },
];

const faqs = [
  {
    q: "Is this the official SAT?",
    a: "No. Examutor is an independent practice tool and is not affiliated with or endorsed by the College Board. Our mocks are Examutor simulations, not official scores.",
  },
  {
    q: "Can I use it on my phone?",
    a: "Yes. Practice, your plan and your progress are built for phones first. Full mocks run on a laptop or tablet, just like test day.",
  },
  {
    q: "Who writes the questions?",
    a: "Every question is original and reviewed by people before it reaches you.",
  },
];

export default function Home() {
  return (
    <div className="relative overflow-x-clip">
      <SiteHeader />

      <main className="pb-24 md:pb-0">
        {/* Band 1, dark hero: poster headline, two pills, the icon quintet. */}
        <section className="band-dark -mt-20 px-4 pb-20 pt-36 text-center sm:px-6 md:pb-28 md:pt-44">
          <p className="eyebrow inline-flex items-center gap-2 rounded-full border-2 border-primary px-4 py-2 text-heading">
            <Sparkles aria-hidden className="size-4 text-primary" strokeWidth={2} />
            Digital SAT prep that adapts to you
          </p>
          {/* The page's one lime keyword. */}
          <h1 className="mx-auto mt-8 max-w-6xl font-display text-[3.6rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[6.5rem] lg:text-[9.5rem]">
            Your SAT <span className="text-pulse">glow-up</span> starts here
          </h1>
          <p className="mx-auto mt-8 max-w-[34rem] text-base leading-relaxed text-foreground md:text-lg">
            Find your gaps in 20 minutes, get a plan that fits your life, and practise in short sets
            wherever you are. Then take full mocks that feel like the real thing.
          </p>
          <div className="mt-8 hidden flex-wrap justify-center gap-3 md:flex">
            <PrimaryButton href="/sign-up">Get started</PrimaryButton>
            <SecondaryButton href="#how">See how it works</SecondaryButton>
          </div>
          <IconTiles className="mt-14 md:mt-20" />
        </section>

        {/* Band 2, cream: what you get. Dark cards, one orange, one lilac. */}
        <section id="features" className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="features-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="features-title" eyebrow="Everything in one place">
              Study smarter, not longer
            </SectionTitle>
            <ul className="mt-10 flex flex-wrap justify-center gap-2">
              {proofPoints.map((p) => (
                <li key={p} className="flex items-center gap-2 rounded-full border-2 border-border px-4 py-2 text-sm font-medium text-heading">
                  <Check aria-hidden className="size-4" strokeWidth={2.5} />
                  {p}
                </li>
              ))}
            </ul>
            <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              <BentoCard className="lg:col-span-2" icon={<Target />} title="A diagnostic that actually diagnoses">
                Twenty minutes tells us which of the SAT skills are holding you back, so you stop
                re-practising what you already know.
                <SkillBars />
              </BentoCard>
              <BentoCard tone="accent" icon={<Flame />} title="Streaks that forgive">
                Miss a day? A streak freeze has your back. Progress should feel good, not stressful.
              </BentoCard>
              <BentoCard icon={<Brain />} title="Hints when you're stuck">
                Ask why an answer is right. Hints come from reviewed explanations, and the answer key never
                comes from AI.
              </BentoCard>
              <BentoCard tone="outline" icon={<Timer />} title="Mocks that feel like test day">
                Two adaptive modules per section, the real timing, a 10-minute break and the same kind of
                tools. Calm, distraction-free screens.
              </BentoCard>
              <BentoCard icon={<ChartLine />} title="Results that tell you what's next">
                Not just a number: your top three skills to fix, each one tap away from a practice set.
              </BentoCard>
            </div>
          </div>
        </section>

        {/* Band 3, dark: how it works, with a live-looking question. */}
        <section id="how" className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="how-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="how-title" eyebrow="How it works">
              Three steps. No fluff.
            </SectionTitle>
            <div className="mt-12 grid items-start gap-10 lg:grid-cols-2">
              <ol className="grid gap-3">
                {steps.map((s, i) => (
                  <li key={s.title} className="flex gap-5 rounded-[var(--radius-lg)] bg-card p-6">
                    <span className="grid size-12 shrink-0 place-items-center rounded-full bg-primary font-display text-xl text-primary-foreground">
                      {i + 1}
                    </span>
                    <span>
                      <span className="block font-display text-2xl leading-[0.95] text-heading">{s.title}</span>
                      <span className="mt-2 block text-muted-foreground">{s.body}</span>
                    </span>
                  </li>
                ))}
              </ol>
              <QuestionPreview />
            </div>
            <div className="mt-16 grid gap-3 sm:grid-cols-3">
              <DeviceChip icon={<Smartphone />} label="Phone" note="5-minute sets on the bus" />
              <DeviceChip icon={<Tablet />} label="Tablet" note="Practice and full mocks" />
              <DeviceChip icon={<Laptop />} label="Laptop" note="Test-day mock experience" />
            </div>
          </div>
        </section>

        {/* Band 4, orange: FAQ as dark question pills over cream answer cards. */}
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

        {/* Band 5, dark: closing poster. */}
        <section id="start" className="band-dark px-4 py-20 text-center sm:px-6 md:py-32">
          <IconTiles size="md" />
          <h2 className="mx-auto mt-12 max-w-5xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-8xl">
            Find out where you stand today
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-foreground">Free diagnostic. No card needed. About 20 minutes.</p>
          <div className="mt-8 flex justify-center">
            <PrimaryButton href="/sign-up">Get started</PrimaryButton>
          </div>
        </section>
      </main>

      <footer className="band-dark border-t border-hairline px-4 py-10 pb-32 text-sm text-muted-foreground md:pb-10">
        <div className="mx-auto max-w-6xl sm:px-2 lg:px-4">
          <p className="font-display text-lg text-heading">examutor</p>
          <p className="mt-2 max-w-2xl">
            Examutor is not affiliated with or endorsed by the College Board. SAT is a trademark registered
            by the College Board. Mock results are Examutor simulations, not official scores.
          </p>
        </div>
      </footer>

      <MobileCtaBar />
    </div>
  );
}

function SiteHeader() {
  // Floating pill nav: dark shell, orange square mark, lime-outlined action.
  return (
    <header className="sticky top-3 z-30 px-3">
      <div className="mx-auto flex h-14 max-w-2xl items-center justify-between gap-2 rounded-full bg-[#232323] pl-2 pr-2 text-[#fdf9f0]">
        <a href="/" className="flex items-center gap-2 font-display text-lg">
          <span aria-hidden className="grid size-10 place-items-center rounded-[14px] bg-[var(--color-ember-orange)] text-[#141414]">
            e
          </span>
          examutor
        </a>
        <nav aria-label="Main" className="flex items-center gap-1 text-[13px] font-medium">
          <a href="#features" className="hidden rounded-full px-3 py-2 hover:bg-[#333] md:inline-block">Features</a>
          <a href="#how" className="hidden rounded-full px-3 py-2 hover:bg-[#333] md:inline-block">How it works</a>
          <a href="#faq" className="hidden rounded-full px-3 py-2 hover:bg-[#333] md:inline-block">FAQ</a>
          <a href="/sign-in" className="inline-flex min-h-10 items-center rounded-full border-2 border-primary px-4">
            Log in
          </a>
        </nav>
      </div>
    </header>
  );
}

/** Phones only: the main action stays in the thumb zone while scrolling. */
function MobileCtaBar() {
  return (
    <div className="pb-safe fixed inset-x-0 bottom-0 z-40 px-4 pt-3 md:hidden">
      <PrimaryButton href="/sign-up" full>
        Get started
      </PrimaryButton>
    </div>
  );
}

function QuestionPreview() {
  const choices = ["3", "5", "7", "15"];
  return (
    <div className="relative mx-auto w-full max-w-md lg:max-w-none" aria-label="Preview of a practice question" role="img">
      <div className="rounded-[var(--radius-xl)] bg-card p-5 sm:p-8">
        <div className="flex items-center justify-between text-sm">
          <span className="eyebrow text-muted-foreground">Linear equations</span>
          <span className="eyebrow inline-flex items-center gap-1.5 rounded-full bg-energy px-3 py-1 text-energy-foreground">
            <Flame aria-hidden className="size-4" strokeWidth={1.5} /> 4 days
          </span>
        </div>
        <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-muted">
          <div className="h-full w-[60%] rounded-full bg-primary" />
        </div>
        <p className="mt-6 font-display text-3xl leading-[0.95] text-heading">If 3x + 7 = 22, what is the value of x?</p>
        <ul className="mt-4 grid gap-2">
          {choices.map((c, i) => {
            const correct = c === "5";
            return (
              <li
                key={c}
                className={`flex min-h-12 items-center gap-3 rounded-[var(--radius-md)] border px-3 ${
                  correct ? "border-success" : "border-hairline"
                }`}
              >
                <span
                  className={`grid size-7 place-items-center rounded-full font-mono text-sm ${
                    correct ? "bg-success text-background" : "border border-border"
                  }`}
                >
                  {String.fromCharCode(65 + i)}
                </span>
                <span className="text-heading">{c}</span>
                {correct && (
                  <span className="ml-auto inline-flex items-center gap-1 text-sm font-medium text-success">
                    <Check aria-hidden className="size-4" /> Correct
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      </div>
      <div className="eyebrow absolute -bottom-4 left-4 rounded-full bg-accent px-3 py-2 text-accent-foreground">
        +1 skill level
      </div>
      <div className="eyebrow absolute -top-4 right-4 hidden items-center gap-1.5 rounded-full bg-primary px-3 py-2 text-primary-foreground sm:inline-flex">
        <Calculator aria-hidden className="size-4" strokeWidth={2} /> Desmos ready
      </div>
    </div>
  );
}

function SkillBars() {
  const skills = [
    { name: "Words in context", value: 82 },
    { name: "Linear functions", value: 64 },
    { name: "Boundaries", value: 41 },
  ];
  return (
    <span className="mt-5 grid gap-3">
      {skills.map((s) => (
        <span key={s.name} className="grid gap-1">
          <span className="flex justify-between text-sm text-foreground">
            {s.name} <span className="tabular-nums text-muted-foreground">{s.value}%</span>
          </span>
          <span className="h-1.5 overflow-hidden rounded-full bg-muted">
            <span className="block h-full rounded-full bg-primary" style={{ width: `${s.value}%` }} />
          </span>
        </span>
      ))}
    </span>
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

function SectionTitle({ id, eyebrow, children }: { id: string; eyebrow: string; children: ReactNode }) {
  return (
    <div className="text-center">
      <p className="eyebrow text-heading">{eyebrow}</p>
      <h2 id={id} className="mx-auto mt-5 max-w-4xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-[6.75rem]">
        {children}
      </h2>
    </div>
  );
}

function PrimaryButton({ href, children, full = false }: { href: string; children: ReactNode; full?: boolean }) {
  return (
    <a
      href={href}
      className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-full bg-primary px-6 font-medium text-primary-foreground transition hover:brightness-105 active:scale-[0.98] ${
        full ? "w-full" : ""
      }`}
    >
      {children} <ArrowRight aria-hidden className="size-5" />
    </a>
  );
}

function SecondaryButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex min-h-12 items-center justify-center rounded-full border-2 border-primary px-6 font-medium text-heading transition hover:bg-primary hover:text-primary-foreground active:scale-[0.98]"
    >
      {children}
    </a>
  );
}
