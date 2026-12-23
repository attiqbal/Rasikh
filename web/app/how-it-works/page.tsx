import type { Metadata } from "next";
import { FAQS, faqJsonLd, pageMeta } from "@/lib/site";
import { JsonLd } from "@/components/json-ld";
import type { ReactNode } from "react";
import {
  BookOpen,
  ChevronDown,
  Brain,
  CalendarCheck,
  ClipboardCheck,
  Clock,
  Home,
  Layers,
  Laptop,
  Lock,
  PlayCircle,
  Repeat,
  ShieldCheck,
  Smartphone,
  Tablet,
  Target,
  Timer,
  UserCheck,
} from "lucide-react";
import { ClosingCta, PageHero, PrimaryButton, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = pageMeta("/how-it-works", "How Rasikh works: test, learn, practise, re-test", "Test, learn, practise and re-test: how the tests, lessons, videos, tutor and plans fit together, plus answers to common questions.");

const loop: { icon: ReactNode; title: string; body: string; tools: string[] }[] = [
  {
    icon: <ClipboardCheck />,
    title: "Test",
    body: "Start with a short check or a full mock. Every answer feeds your skill map, so you see where you stand on each skill.",
    tools: ["Starting check", "Full mock exams", "Skill map"],
  },
  {
    icon: <BookOpen />,
    title: "Learn",
    body: "Open the lesson for a weak skill. Read it a step at a time, watch the short video where a skill has one, and ask the tutor when something does not click.",
    tools: ["Lessons", "Videos (SAT)", "Built-in tutor", "AI tutor (add-on)", "Trap guide"],
  },
  {
    icon: <Layers />,
    title: "Practise",
    body: "Short sets on that exact skill with an explanation after every answer. Missed questions turn into flashcards that come back until they stick.",
    tools: ["Practice sets", "Flashcards", "Spot the trap"],
  },
  {
    icon: <Repeat />,
    title: "Re-test",
    body: "A new mock shows what moved and picks the next thing to fix. A study plan keeps the whole loop on a calendar.",
    tools: ["Mock results", "Study plan", "Streaks"],
  },
];

// The signed-in menu, explained. Keep in step with components/app-nav.tsx.
const menu: { icon: ReactNode; title: string; body: string }[] = [
  { icon: <Home />, title: "Home", body: "Only what to do now: your daily set, the one skill to work on next and today's study plan tasks." },
  { icon: <PlayCircle />, title: "Learn", body: "Every topic in order, each lesson with its videos, and the trap guide." },
  { icon: <Target />, title: "Practice", body: "Quick sets, the skill map, flashcards, your common traps and the Spot the trap game." },
  { icon: <Timer />, title: "Mock", body: "Full timed mocks or a relaxed practice mode, a results breakdown, and a short guide to how your test works." },
];

const promises: { icon: ReactNode; title: string; body: string }[] = [
  { icon: <ShieldCheck />, title: "Researched, cross-examined questions", body: "Every question and lesson is developed for Rasikh from careful research into the real test, then cross-examined by independent reviews before students see it." },
  { icon: <Clock />, title: "A fair clock", body: "Timers, marking and scores come from fixed, checked rules on our server. Never from an AI." },
  { icon: <Brain />, title: "A tutor that teaches", body: "The AI tutor gives hints and explains reviewed solutions. It is never available during a mock." },
  { icon: <UserCheck />, title: "Guardians in control", body: "Students aged 13 to 17 need a guardian's consent. The AI tutor is a separate choice the guardian makes." },
  { icon: <Lock />, title: "Only what we need", body: "We ask for an age range, never a birth date, and we never show ads." },
];

export default function HowItWorks() {
  return (
    <SitePage current="/how-it-works">
      <PageHero eyebrow="How it works" title={<>Test. Learn. <span className="text-pulse">Improve.</span></>}>
        <p>
          Rasikh joins testing and tuition into one loop. Tests find the gaps, lessons and the tutor close them,
          practice locks them in, and the next test proves it.
        </p>
      </PageHero>

      <section className="band-dark px-4 pb-20 sm:px-6 md:pb-28" aria-label="The four steps">
        <ol className="mx-auto grid max-w-6xl gap-4 md:grid-cols-2">
          {loop.map((s, i) => (
            <li key={s.title} className="rounded-[var(--radius-lg)] bg-card p-6 md:p-8">
              <span className="flex items-center gap-3">
                <span className="grid size-12 shrink-0 place-items-center rounded-full bg-primary font-display text-xl text-primary-foreground">{i + 1}</span>
                <span aria-hidden className="text-primary [&>svg]:size-6 [&>svg]:stroke-[1.75]">{s.icon}</span>
              </span>
              <h2 className="mt-5 font-display text-4xl leading-[0.9] text-heading">{s.title}</h2>
              <p className="mt-3 leading-relaxed">{s.body}</p>
              <ul className="mt-5 flex flex-wrap gap-2" aria-label={`${s.title} tools`}>
                {s.tools.map((t) => (
                  <li key={t} className="rounded-full border-2 border-hairline px-3 py-1 text-sm text-heading">{t}</li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="menu-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="menu-title" eyebrow="Inside the app">Four tabs, everything in reach</SectionTitle>
          <p className="mx-auto mt-6 max-w-xl text-center text-heading">
            After you sign in, the same four tabs sit at the bottom of your phone or the top of your laptop.
          </p>
          <ul className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {menu.map((m) => (
              <li key={m.title} className="band-dark rounded-[var(--radius-lg)] p-6">
                <span aria-hidden className="grid size-12 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-6">{m.icon}</span>
                <p className="mt-5 font-display text-2xl leading-[0.95]">{m.title}</p>
                <p className="mt-2 text-sm leading-relaxed text-foreground">{m.body}</p>
              </li>
            ))}
          </ul>
          <div className="mt-10 flex justify-center">
            <a href="/exam-prep#look-inside" className="inline-flex min-h-12 items-center justify-center rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
              Try sample screens without an account
            </a>
          </div>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="promise-title">
        <div className="mx-auto max-w-6xl">
          <SectionTitle id="promise-title" eyebrow="Our promises">Fair, careful, honest</SectionTitle>
          <ul className="mt-12 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {promises.map((p) => (
              <li key={p.title} className="flex gap-4 rounded-[var(--radius-lg)] bg-card p-6">
                <span aria-hidden className="mt-1 text-primary [&>svg]:size-6">{p.icon}</span>
                <span>
                  <span className="block font-medium text-heading">{p.title}</span>
                  <span className="mt-1 block text-sm leading-relaxed text-muted-foreground">{p.body}</span>
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-12 grid gap-3 sm:grid-cols-3">
            <Device icon={<Smartphone />} label="Phone" note="Practice, lessons, videos and your plan" />
            <Device icon={<Tablet />} label="Tablet" note="All of that, plus full mocks" />
            <Device icon={<Laptop />} label="Laptop" note="The closest thing to test day" />
          </div>
          <div className="mt-12 flex flex-wrap justify-center gap-3">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
            <SecondaryButton href="/courses/sat">See the SAT course</SecondaryButton>
          </div>
        </div>
      </section>
      {/* General questions; moved here from the home page (2026-11-05). Also marked up as FAQPage. */}
      <section id="faq" className="band-orange scroll-mt-20 px-4 py-20 sm:px-6 md:py-28" aria-labelledby="faq-title">
        <JsonLd data={faqJsonLd(FAQS)} />
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="faq-title" eyebrow="FAQ">
            Good to know
          </SectionTitle>
          <div className="mt-10 grid gap-3">
            {FAQS.map((f, i) => (
              <details key={f.q} open={i === 0} className="group [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
                  <h3 className="text-base font-medium text-[#fdf9f0]">{f.q}</h3>
                  <ChevronDown aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-180" strokeWidth={2} />
                </summary>
                <p className="mt-2 rounded-[28px] bg-card p-6 text-heading">{f.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}

function Device({ icon, label, note }: { icon: ReactNode; label: string; note: string }) {
  return (
    <span className="flex items-center gap-3 rounded-full border-2 border-hairline px-5 py-3 text-foreground">
      <span aria-hidden className="text-primary [&>svg]:size-6 [&>svg]:stroke-[1.5]">{icon}</span>
      <span className="grid">
        <span className="font-medium text-heading">{label}</span>
        <span className="text-sm text-muted-foreground">{note}</span>
      </span>
    </span>
  );
}
