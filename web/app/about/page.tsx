import type { Metadata } from "next";
import { ClosingCta, PageHero, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = {
  title: "About: Examutor",
  description: "Examutor is an online testing and tuition service. Original questions, people-reviewed lessons, fair scoring.",
};

const values = [
  {
    title: "Teach, don't just test",
    body: "A score on its own does not help anyone improve. Every question comes with an explanation, every skill with a lesson, and every miss becomes something to practise.",
  },
  {
    title: "Our own work, checked by people",
    body: "Questions, lessons and videos are written for Examutor. Nothing is copied from official test material. People review each one before it is used.",
  },
  {
    title: "Rules decide scores, not AI",
    body: "Answer keys, timers and results come from fixed, tested rules on our server. AI helps explain and coach, but it never marks your work.",
  },
  {
    title: "Safe for teenagers",
    body: "Students aged 13 to 17 join with a guardian's consent. We ask for an age range only, keep personal data to a minimum and never show ads.",
  },
];

export default function About() {
  return (
    <SitePage current="/about">
      <PageHero eyebrow="About us" title={<>Built to <span className="text-pulse">teach</span></>}>
        <p>
          Examutor is an online testing and tuition service. We started with the Digital SAT. A practice test can show you
          where you are stuck; we want to show you how to get unstuck too.
        </p>
      </PageHero>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="values-title">
        <div className="mx-auto max-w-5xl">
          <SectionTitle id="values-title" eyebrow="What we believe">How we work</SectionTitle>
          <ol className="mt-12 grid gap-4 md:grid-cols-2">
            {values.map((v, i) => (
              <li key={v.title} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <span className="font-display text-5xl text-primary">0{i + 1}</span>
                <h2 className="mt-4 font-display text-3xl leading-[0.9]">{v.title}</h2>
                <p className="mt-3 leading-relaxed text-foreground">{v.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="now-title">
        <div className="mx-auto max-w-3xl text-center">
          <SectionTitle id="now-title" eyebrow="Where we are">Early days</SectionTitle>
          <p className="mt-8 leading-relaxed text-foreground">
            Examutor is in private testing. The Digital SAT course is first; more exams will follow once it is right.
            Prices, the final plan line-up and our legal terms will be published before we open to everyone.
          </p>
          <p className="mt-6 text-sm text-muted-foreground">
            Examutor is not affiliated with or endorsed by the College Board. SAT is a trademark registered by the College
            Board. Mock results are Examutor estimates, not official scores.
          </p>
          <div className="mt-10 flex flex-wrap justify-center gap-3">
            <SecondaryButton href="/how-it-works">How it works</SecondaryButton>
            <SecondaryButton href="/courses/sat">The SAT course</SecondaryButton>
          </div>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
