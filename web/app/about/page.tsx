import type { Metadata } from "next";
import { DISCLAIMER, pageMeta } from "@/lib/site";
import { ClosingCta, PageHero, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = pageMeta("/about", "About Rasikh exam prep: SAT, GRE and GMAT", "Rasikh is made for the student who knew it, got it wrong anyway and wants to know why. Practice, lessons and mock exams for the SAT, GRE and GMAT.");

const moments = [
  {
    title: "“I knew that!”",
    body: "You did. You read the question too fast, solved for x when it asked for 2x, or picked the answer that sounded smart. That is not a lack of ability, it is a habit, and habits can be fixed. Rasikh names yours and shows you when you dodge it.",
  },
  {
    title: "Stuck at 11pm",
    body: "Nobody to ask, and the answer key only says “C”. So you can ask the tutor. The built-in tutor gives hints from notes written for each question, and the optional AI tutor nudges you one step at a time instead of dumping the whole solution. Stop the moment it clicks.",
  },
  {
    title: "Same score, third time",
    body: "Taking another full test and hoping is exhausting. Instead, every miss turns into a few short questions on exactly that skill, so the next attempt is different for a reason.",
  },
  {
    title: "Test-day nerves",
    body: "Part of the fear is the unknown: the timer, the screen, the pressure. The mock runs on a real-feeling clock, so by test day it already feels familiar.",
  },
];

const promises = [
  "You can be wrong here. Nothing is judged, and every miss is just information.",
  "No ads and no selling your data, ever.",
  "No copied test material. Every question and lesson is written for Rasikh, developed from careful research and cross-examined by independent reviews.",
  "No score promises. Our mock score is an honest estimate, and we say so.",
];

export default function About() {
  return (
    <SitePage current="/about">
      <PageHero eyebrow="About exam prep" title={<>Made for the <span className="text-pulse">late-night</span> you</>}>
        <p>
          The one with a phone in one hand, a practice question that will not make sense, and a test that feels a long way
          off and far too close at the same time. Rasikh exam prep is built for that person.
        </p>
        <p className="mt-4 text-base">
          This page is about the exam preparation courses for the SAT, the GRE and the GMAT. Rasikh for schools, the
          learning platform for Qatar&apos;s classrooms, is on the <a href="/" className="font-medium underline underline-offset-4">front page</a>.
        </p>
      </PageHero>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="moments-title">
        <div className="mx-auto max-w-5xl">
          <SectionTitle id="moments-title" eyebrow="Sound familiar?">We have all been there</SectionTitle>
          <ol className="mt-12 grid gap-4 md:grid-cols-2">
            {moments.map((m) => (
              <li key={m.title} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="font-display text-3xl leading-[0.9]">{m.title}</h3>
                <p className="mt-4 leading-relaxed text-foreground">{m.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="idea-title">
        <div className="mx-auto max-w-3xl text-center">
          <SectionTitle id="idea-title" eyebrow="The idea">A wrong answer is useful</SectionTitle>
          <p className="mt-8 text-lg leading-relaxed text-foreground">
            A score tells you where you are. It cannot tell you why. So we spend less time on the number and more on the
            reason behind each mistake, because that is the part you can actually change.
          </p>
          <p className="mt-6 text-lg leading-relaxed text-foreground">
            Study in ten minutes on the bus or an hour at the desk. Either way, the next thing you see is chosen because
            it helps you.
          </p>
        </div>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="promises-title">
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="promises-title" eyebrow="Our side of the deal">Straight with you</SectionTitle>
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
            Rasikh exam prep is open, and all the practice, lessons, videos and mocks are free. A paid plan adds a day-by-day schedule to your test date. The Digital SAT came first; the GRE and the GMAT
            followed, and more exams come once each one is right. Our <a href="/packages" className="font-medium text-primary underline underline-offset-4">prices</a> and{" "}
            <a href="/legal" className="font-medium text-primary underline underline-offset-4">legal terms</a> are public.
          </p>
          <p className="mt-6 text-sm text-muted-foreground">
            {DISCLAIMER}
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
