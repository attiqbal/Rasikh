import type { Metadata } from "next";
import type { ReactNode } from "react";
import { ClosingCta, PageHero, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = {
  title: "About: Examutor",
  description: "Why Examutor exists, in the founder's own words: tuition that finds the reason behind each mistake, not just the score.",
};

/**
 * DRAFT: anything wrapped in <Fill> is a fact only the founder can give (name, story, numbers,
 * contact). It renders as an orange highlight with a dashed edge so it cannot be missed on review. Every <Fill> must
 * be replaced with real text, or the sentence cut, before the site opens to the public. Never
 * invent credentials, student counts or results to fill one.
 */
function Fill({ children }: { children: ReactNode }) {
  return (
    <mark
      data-placeholder
      className="rounded-[4px] border-2 border-dashed border-[#141414] bg-accent px-1.5 text-[#141414] [box-decoration-break:clone]"
      title="Placeholder: Atif to fill in"
    >
      [{children}]
    </mark>
  );
}

const habits = [
  {
    title: "Name the trap",
    body: "Most wrong answers are not random. They are the same few slips, made again and again: reading the question too fast, solving for x when it asked for 2x, picking the answer that sounds clever. Examutor gives each slip a name, keeps a list of yours, and shows you when you dodge one.",
  },
  {
    title: "A nudge before the answer",
    body: "When you are stuck, a good tutor does not hand over the working. They ask the question that gets you moving. Hints here come one step at a time, so you can stop the moment it clicks.",
  },
  {
    title: "The clock is part of the lesson",
    body: "Knowing how to do it is half the job. Doing it in 35 minutes, on a screen, with a timer in the corner, is the other half. The mock runs on the real test's timings and layout, so the day itself feels familiar.",
  },
  {
    title: "AI explains, rules mark",
    body: "The AI tutor is there to talk a problem through, at 11pm, as many times as you need. It never decides whether you are right. Answer keys, timers and scores come from fixed, tested rules, and every question is checked by a person first.",
  },
];

const promises = [
  "No ads, ever, and no selling your data.",
  "No copied test material. Every question and lesson is written for Examutor.",
  "No score guarantees. Our mock score is an honest estimate, and we say so on the page.",
  "Students aged 13 to 17 join with a guardian's consent, and we ask only for the personal details we need.",
];

export default function About() {
  return (
    <SitePage current="/about">
      <PageHero eyebrow="Why this exists" title={<>Scores don&apos;t <span className="text-pulse">teach</span></>}>
        <p>
          Hi, I&apos;m <Fill>your name as you want students to see it</Fill>. I built Examutor because I kept watching
          students take practice test after practice test and get the same score back. The tests told them <em>where</em>{" "}
          they were. Nothing told them <em>why</em>.
        </p>
      </PageHero>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="story-title">
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="story-title" eyebrow="How it started">The same mistake twice</SectionTitle>
          <div className="mt-12 space-y-6 text-lg leading-relaxed">
            <p>
              <Fill>
                Who you teach and for how long, in one sentence. For example: &quot;I have been tutoring maths and English
                for N years, mostly students aged 15 to 18 in CITY.&quot;
              </Fill>
            </p>
            <p>
              <Fill>
                One real student moment, with no names. For example: a student who kept losing marks on the same kind of
                question, what you noticed, and what changed once you named the habit.
              </Fill>
            </p>
            <p>
              That is the whole idea behind Examutor. A wrong answer is useful once you know the reason behind it. One
              tutor can find that reason for a handful of students a week. I wanted every student to have it, on their
              phone, between lessons, at whatever hour they actually study.
            </p>
            <p>
              <Fill>
                Anything you tried before this, if you want to mention it. For example, the mock test platform you ran
                before, and what it taught you about what students need.
              </Fill>
            </p>
          </div>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="habits-title">
        <div className="mx-auto max-w-5xl">
          <SectionTitle id="habits-title" eyebrow="What I do differently">Tutoring habits, built in</SectionTitle>
          <p className="mx-auto mt-8 max-w-2xl text-center leading-relaxed text-foreground">
            These are the things I do with a student across the table. Examutor is my attempt to do them for you, every
            time you practise.
          </p>
          <ol className="mt-12 grid gap-4 md:grid-cols-2">
            {habits.map((h, i) => (
              <li key={h.title} className="rounded-[var(--radius-lg)] border border-hairline bg-card p-6 md:p-8">
                <span className="font-display text-5xl text-primary">0{i + 1}</span>
                <h3 className="mt-4 font-display text-3xl leading-[0.9]">{h.title}</h3>
                <p className="mt-3 leading-relaxed text-foreground">{h.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="promises-title">
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="promises-title" eyebrow="What I won't do">Straight with you</SectionTitle>
          <ul className="mt-12 space-y-4">
            {promises.map((p) => (
              <li key={p} className="band-dark rounded-[var(--radius-lg)] px-6 py-5 text-lg leading-snug">
                {p}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="now-title">
        <div className="mx-auto max-w-3xl text-center">
          <SectionTitle id="now-title" eyebrow="Where we are">Early, on purpose</SectionTitle>
          <p className="mt-8 leading-relaxed text-foreground">
            Examutor is in private testing with a small group. The Digital SAT is the first course because{" "}
            <Fill>why SAT first, in your words</Fill>. More exams come once this one is right, not before. Prices and our
            legal terms will be published before we open to everyone.
          </p>
          <p className="mt-6 leading-relaxed text-foreground">
            If something on Examutor is wrong, confusing or just not helping, tell me. I read every message:{" "}
            <Fill>contact email</Fill>.
          </p>
          <p className="mt-6 text-heading">
            <Fill>sign-off, for example your first name</Fill>
          </p>
          <p className="mt-10 text-sm text-muted-foreground">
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
