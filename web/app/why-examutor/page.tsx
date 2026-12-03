import type { Metadata } from "next";
import { pageMeta } from "@/lib/site";
import { ClosingCta, PageHero, PrimaryButton, SecondaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = pageMeta(
  "/why-examutor",
  "Why Examutor",
  "What students and parents say they dislike about test prep (auto-renewing plans, hidden refund rules, hundreds of video hours, questions that feel nothing like the real test) and what Examutor does instead.",
);

// Written from themes that recur in public reviews of prep products (forums, review sites, app
// stores), checked 2026-12-03; see docs/product/COMPETITOR_REVIEW_2026-12-03.md. No brand is
// named and no rival is judged here. Every "what we do" line must stay true on the live site, and
// the last card says what we do not have (CLAUDE.md invariant 9: no score claims).
const points: { complaint: string; answer: string }[] = [
  {
    complaint: "“It renewed and I did not notice.”",
    answer: "Every study plan is one payment for a set time. Nothing renews by itself, so there is no card to cancel and no surprise charge.",
  },
  {
    complaint: "“The guarantee has so much fine print I could never claim it.”",
    answer: "We do not sell a score guarantee. We would rather show you your own progress than promise a number. If you want your money back, you write to us and we answer every request.",
  },
  {
    complaint: "“Hundreds of hours of video before I see one question.”",
    answer: "Lessons are short and read a step at a time. Videos are a few minutes each, with captions, and every one ends in a practice set on that exact skill.",
  },
  {
    complaint: "“I got it wrong and had no idea why.”",
    answer: "Every answer choice has a reason, and the tutor can retell it more simply. A missed question becomes a flashcard that returns until it sticks.",
  },
  {
    complaint: "“The practice felt nothing like test day.”",
    answer: "Mocks run on a server clock with the real section and module shape, the tools you get on the day, and breaks you can use. Practice mode is relaxed, mock mode is strict, and you choose.",
  },
  {
    complaint: "“I do not know what to study next.”",
    answer: "A starting check builds a skill map. Home shows one thing to do now, and a study plan puts the rest on a calendar that moves when your results do.",
  },
  {
    complaint: "“The app looks like it was built years ago.”",
    answer: "It is phone first, installs on your home screen like an app and has a dark, low-glare look for late-night study.",
  },
  {
    complaint: "“Support only sent canned replies.”",
    answer: "Write to support@examutor.com and we reply to every message. During a mock, Ask the examiner reaches us without leaving the test.",
  },
];

export default function WhyExamutor() {
  return (
    <SitePage current="/why-examutor">
      <PageHero eyebrow="Why Examutor" title={<>Fixing what students <span className="text-pulse">dislike</span></>}>
        <p>
          We read what students and parents say about test prep in public reviews. The same complaints come up again and
          again. Here is each one, and what we do about it.
        </p>
      </PageHero>

      <section className="band-dark px-4 pb-20 sm:px-6 md:pb-28" aria-label="Complaints and answers">
        <ul className="mx-auto grid max-w-6xl gap-4 md:grid-cols-2">
          {points.map((p) => (
            <li key={p.complaint} className="rounded-[var(--radius-lg)] bg-card p-6 md:p-8">
              <p className="font-display text-3xl leading-[0.95] text-heading">{p.complaint}</p>
              <p className="mt-4 leading-relaxed">{p.answer}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="honest-title">
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="honest-title" eyebrow="Straight talk">What we do not have yet</SectionTitle>
          <ul className="mt-10 grid gap-3 text-heading">
            <li className="rounded-[28px] bg-card p-6">We are new, so there is no long record of reviews. Try the free plan before you pay for anything.</li>
            <li className="rounded-[28px] bg-card p-6">Our questions are written for Examutor. We never copy official questions, and the official practice tests from each exam body are still worth taking.</li>
            <li className="rounded-[28px] bg-card p-6">No live classes and no private tutors. The tutor is software: a built-in tutor for everyone and an optional AI tutor, and neither is available during a mock.</li>
            <li className="rounded-[28px] bg-card p-6">Mock results are Examutor estimates, not official scores, and we do not promise a score.</li>
          </ul>
          <div className="mt-12 flex flex-wrap justify-center gap-3">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
            <SecondaryButton href="/packages">See packages and prices</SecondaryButton>
          </div>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
