import type { ReactNode } from "react";
import {
  ArrowRight,
  Brain,
  Calculator,
  ChartLine,
  Check,
  ChevronDown,
  Flame,
  Laptop,
  Route,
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
      <Glow />
      <SiteHeader />

      <main className="mx-auto max-w-6xl px-4 pb-32 sm:px-6 md:pb-20 lg:px-8">
        {/* Hero: stacked on phones and tablet portrait, side by side from lg. */}
        <section className="grid items-center gap-10 pt-8 md:pt-14 lg:grid-cols-[1.1fr_0.9fr] lg:gap-14 lg:pt-20">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1 text-sm font-medium">
              <Sparkles aria-hidden className="size-4 text-primary" />
              Digital SAT prep that adapts to you
            </span>
            <h1 className="mt-5 font-display text-[2.5rem] font-extrabold leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
              Your SAT glow-up{" "}
              <span className="relative isolate whitespace-nowrap">
                <span className="absolute inset-x-[-6px] inset-y-[6%] -z-10 -rotate-1 rounded-md bg-accent" aria-hidden />
                <span className="text-accent-foreground">starts here.</span>
              </span>
            </h1>
            <p className="mt-5 max-w-[34rem] text-lg leading-relaxed text-muted-foreground">
              Find your gaps in 20 minutes, get a plan that fits your life, and practise in short sets
              wherever you are. Then take full mocks that feel like the real thing.
            </p>
            <div className="mt-8 hidden flex-wrap gap-3 md:flex">
              <PrimaryButton href="#start">Start free diagnostic</PrimaryButton>
              <SecondaryButton href="#how">See how it works</SecondaryButton>
            </div>
          </div>
          <QuestionPreview />
        </section>

        {/* Proof strip: swipeable row on phones, wraps on bigger screens. */}
        <section aria-label="What you get" className="-mx-4 mt-14 sm:mx-0">
          {/* tabIndex lets keyboard users scroll the row on phones (WCAG 2.1.1). */}
          <ul
            tabIndex={0}
            className="flex snap-x gap-2 overflow-x-auto px-4 pb-2 [scrollbar-width:none] sm:flex-wrap sm:justify-center sm:px-0">
            {proofPoints.map((p) => (
              <li
                key={p}
                className="flex shrink-0 snap-start items-center gap-2 rounded-full border border-border bg-card px-4 py-2 text-sm font-medium"
              >
                <Check aria-hidden className="size-4 text-success" />
                {p}
              </li>
            ))}
          </ul>
        </section>

        {/* Bento: 1 column on phones, 2 on tablet portrait, 3 from lg. */}
        <section id="features" className="mt-20" aria-labelledby="features-title">
          <SectionTitle id="features-title" eyebrow="Everything in one place">
            Study smarter, not longer
          </SectionTitle>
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
            <BentoCard icon={<Timer />} title="Mocks that feel like test day">
              Two adaptive modules per section, the real timing, a 10-minute break and the same kind of
              tools. Calm, distraction-free screens.
            </BentoCard>
            <BentoCard className="md:col-span-2 lg:col-span-1" tone="primary" icon={<ChartLine />} title="Results that tell you what's next">
              Not just a number: your top three skills to fix, each one tap away from a practice set.
            </BentoCard>
            <BentoCard className="md:col-span-2 lg:col-span-3" icon={<Route />} title="Made for every screen">
              <span className="mt-4 grid gap-3 sm:grid-cols-3">
                <DeviceChip icon={<Smartphone />} label="Phone" note="5-minute sets on the bus" />
                <DeviceChip icon={<Tablet />} label="Tablet" note="Practice and full mocks" />
                <DeviceChip icon={<Laptop />} label="Laptop" note="Test-day mock experience" />
              </span>
            </BentoCard>
          </div>
        </section>

        <section id="how" className="mt-24" aria-labelledby="how-title">
          <SectionTitle id="how-title" eyebrow="How it works">
            Three steps. No fluff.
          </SectionTitle>
          <ol className="mt-10 grid gap-4 md:grid-cols-3">
            {steps.map((s, i) => (
              <li key={s.title} className="rounded-[var(--radius-lg)] border border-border bg-card p-6">
                <span className="grid size-10 place-items-center rounded-full bg-primary font-display text-lg font-bold text-primary-foreground">
                  {i + 1}
                </span>
                <h3 className="mt-4 font-display text-xl font-bold">{s.title}</h3>
                <p className="mt-2 text-muted-foreground">{s.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <section id="faq" className="mx-auto mt-24 max-w-3xl" aria-labelledby="faq-title">
          <SectionTitle id="faq-title" eyebrow="Questions">
            Good to know
          </SectionTitle>
          <div className="mt-8 divide-y divide-border rounded-[var(--radius-lg)] border border-border bg-card">
            {faqs.map((f) => (
              <details key={f.q} className="group px-5 py-1 [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 font-semibold">
                  {f.q}
                  <ChevronDown aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-180" />
                </summary>
                <p className="pb-5 text-muted-foreground">{f.a}</p>
              </details>
            ))}
          </div>
        </section>

        <section
          id="start"
          className="mt-24 rounded-[var(--radius-xl)] bg-primary px-6 py-12 text-center text-primary-foreground md:px-12"
        >
          <h2 className="font-display text-3xl font-extrabold tracking-tight md:text-4xl">
            Find out where you stand today.
          </h2>
          <p className="mx-auto mt-3 max-w-xl opacity-90">Free diagnostic. No card needed. About 20 minutes.</p>
          <a
            href="#start"
            className="mt-8 inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-md)] bg-accent px-6 font-semibold text-accent-foreground transition active:scale-[0.98]"
          >
            Start free diagnostic <ArrowRight aria-hidden className="size-5" />
          </a>
        </section>
      </main>

      <footer className="border-t border-border px-4 py-10 pb-32 text-sm text-muted-foreground md:pb-10">
        <div className="mx-auto max-w-6xl sm:px-2 lg:px-4">
          <p className="font-display text-base font-bold text-foreground">Examutor</p>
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
  return (
    <header className="sticky top-0 z-30 border-b border-border/60 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <a href="/" className="font-display text-xl font-extrabold tracking-tight">
          examutor<span className="text-primary">.</span>
        </a>
        <nav aria-label="Main" className="flex items-center gap-1 text-sm font-medium">
          <a href="#features" className="hidden rounded-md px-3 py-2 hover:bg-muted md:inline-block">
            Features
          </a>
          <a href="#how" className="hidden rounded-md px-3 py-2 hover:bg-muted md:inline-block">
            How it works
          </a>
          <a href="#faq" className="hidden rounded-md px-3 py-2 hover:bg-muted md:inline-block">
            FAQ
          </a>
          <a href="#start" className="inline-flex min-h-11 items-center rounded-md px-3 hover:bg-muted">
            Log in
          </a>
          <a
            href="#start"
            className="ml-1 hidden min-h-11 items-center rounded-[var(--radius-md)] bg-foreground px-4 font-semibold text-background md:inline-flex"
          >
            Get started
          </a>
        </nav>
      </div>
    </header>
  );
}

/** Phones only: the main action stays in the thumb zone while scrolling. */
function MobileCtaBar() {
  return (
    <div className="pb-safe fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/90 px-4 pt-3 backdrop-blur-md md:hidden">
      <PrimaryButton href="#start" full>
        Start free diagnostic
      </PrimaryButton>
    </div>
  );
}

function QuestionPreview() {
  const choices = ["3", "5", "7", "15"];
  return (
    <div className="relative mx-auto w-full max-w-md lg:max-w-none" aria-label="Preview of a practice question" role="img">
      <div className="animate-float rounded-[var(--radius-xl)] border border-border bg-card p-5 shadow-[0_20px_60px_-20px_rgb(91_61_245/0.35)] sm:p-6">
        <div className="flex items-center justify-between text-sm">
          <span className="font-semibold">Linear equations</span>
          <span className="inline-flex items-center gap-1 rounded-full bg-energy px-2.5 py-1 font-semibold text-energy-foreground">
            <Flame aria-hidden className="size-4" /> 4 days
          </span>
        </div>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
          <div className="h-full w-[60%] rounded-full bg-primary" />
        </div>
        <p className="mt-5 text-lg font-medium">If 3x + 7 = 22, what is the value of x?</p>
        <ul className="mt-4 grid gap-2">
          {choices.map((c, i) => {
            const correct = c === "5";
            return (
              <li
                key={c}
                className={`flex min-h-12 items-center gap-3 rounded-[var(--radius-md)] border px-3 ${
                  correct ? "border-success bg-success/10" : "border-border"
                }`}
              >
                <span
                  className={`grid size-7 place-items-center rounded-full text-sm font-bold ${
                    correct ? "bg-success text-white" : "bg-muted"
                  }`}
                >
                  {String.fromCharCode(65 + i)}
                </span>
                <span className="font-medium">{c}</span>
                {correct && (
                  <span className="ml-auto inline-flex items-center gap-1 text-sm font-semibold text-success">
                    <Check aria-hidden className="size-4" /> Correct
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      </div>
      <div className="absolute -bottom-4 -left-2 rotate-[-4deg] rounded-full bg-accent px-4 py-2 text-sm font-bold text-accent-foreground shadow-lg sm:-left-6">
        +1 skill level
      </div>
      <div className="absolute -right-2 -top-4 hidden rotate-3 items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1.5 text-sm font-semibold shadow-md sm:inline-flex">
        <Calculator aria-hidden className="size-4 text-primary" /> Desmos ready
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
          <span className="flex justify-between text-sm font-medium text-foreground">
            {s.name} <span className="tabular-nums text-muted-foreground">{s.value}%</span>
          </span>
          <span className="h-2 overflow-hidden rounded-full bg-muted">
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
  tone?: "default" | "accent" | "primary";
}) {
  const tones = {
    default: "bg-card border-border",
    accent: "bg-accent text-accent-foreground border-transparent",
    primary: "bg-primary text-primary-foreground border-transparent",
  };
  const body = tone === "default" ? "text-muted-foreground" : "opacity-90";
  return (
    <article className={`rounded-[var(--radius-xl)] border p-6 md:p-7 ${tones[tone]} ${className}`}>
      <span
        aria-hidden
        className={`grid size-11 place-items-center rounded-[var(--radius-md)] [&>svg]:size-5 ${
          tone === "default" ? "bg-muted text-primary" : "bg-black/10"
        }`}
      >
        {icon}
      </span>
      <h3 className="mt-5 font-display text-xl font-bold md:text-2xl">{title}</h3>
      <p className={`mt-2 leading-relaxed ${body}`}>{children}</p>
    </article>
  );
}

function DeviceChip({ icon, label, note }: { icon: ReactNode; label: string; note: string }) {
  return (
    <span className="flex items-center gap-3 rounded-[var(--radius-lg)] bg-muted p-4 text-foreground">
      <span aria-hidden className="text-primary [&>svg]:size-6">
        {icon}
      </span>
      <span className="grid">
        <span className="font-semibold">{label}</span>
        <span className="text-sm text-muted-foreground">{note}</span>
      </span>
    </span>
  );
}

function SectionTitle({ id, eyebrow, children }: { id: string; eyebrow: string; children: ReactNode }) {
  return (
    <div className="text-center">
      <p className="text-sm font-semibold uppercase tracking-widest text-primary">{eyebrow}</p>
      <h2 id={id} className="mt-2 font-display text-3xl font-extrabold tracking-tight md:text-4xl">
        {children}
      </h2>
    </div>
  );
}

function PrimaryButton({ href, children, full = false }: { href: string; children: ReactNode; full?: boolean }) {
  return (
    <a
      href={href}
      className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-[var(--radius-md)] bg-primary px-6 font-semibold text-primary-foreground transition hover:brightness-110 active:scale-[0.98] ${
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
      className="inline-flex min-h-12 items-center justify-center rounded-[var(--radius-md)] border border-border bg-card px-6 font-semibold transition hover:bg-muted active:scale-[0.98]"
    >
      {children}
    </a>
  );
}

function Glow() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[640px] overflow-hidden">
      <div className="absolute -left-32 -top-40 size-[520px] rounded-full bg-primary/20 blur-3xl" />
      <div className="absolute -right-24 top-20 size-[380px] rounded-full bg-accent/30 blur-3xl" />
    </div>
  );
}
