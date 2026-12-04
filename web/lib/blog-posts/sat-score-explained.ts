import type { BlogPost } from "../blog.ts";

export const post: BlogPost = {
  slug: "sat-score-explained",
  title: "How the Digital SAT score works: 400 to 1600 explained",
  metaTitle: "Digital SAT score explained: 400 to 1600",
  description: "How the two section scores add up to a total from 400 to 1600, why the modules matter, and why any practice score from any provider is an estimate.",
  exam: "sat",
  audience: "Students and parents trying to read a score report or a practice score",
  published: "2026-12-03",
  updated: "2026-12-03",
  keyPoints: [
    "The total score runs from 400 to 1600 and is the sum of two section scores, each from 200 to 800.",
    "The two sections are Reading and Writing, and Math.",
    "Your performance on the first module of a section affects which second module you see.",
    "The exact conversion from questions right to a scaled score is not public, so every practice score is an estimate.",
  ],
  blocks: [
    { t: "p", text: "A single number, such as 1250, hides how it was built. Here is what the structure of the score tells you, and what it cannot." },
    { t: "h2", text: "The scale" },
    { t: "ul", items: [
      "Reading and Writing is scored from 200 to 800.",
      "Math is scored from 200 to 800.",
      "The two are added to give a total from 400 to 1600.",
    ] },
    { t: "p", text: "So 400 is the lowest possible total and 1600 the highest. Each section counts for half of the total, which means a strong Math score cannot hide a very weak Reading and Writing score, and the reverse." },
    { t: "h2", text: "Why you cannot just count correct answers" },
    { t: "p", text: "The test is adaptive by module. Two students can answer the same number of questions correctly and receive different scores, because the score takes into account which questions you faced, not only how many you got right. The test maker converts performance to the scale using methods it does not publish in full, and it keeps the meaning of a score the same from one test date to the next." },
    { t: "p", text: "That is also why you will not find an official \"raw score table\" for the Digital SAT that you could use to convert a practice test by hand." },
    { t: "h2", text: "What a practice score really is" },
    { t: "p", text: "Any practice score from a prep provider, including Examutor, is an estimate built from public information. It is useful for tracking direction (is it going up over several mocks?) and for finding weak skills. It is not a prediction of your official score, and it should never be quoted as one. In our mocks, the score is always labelled as an estimate." },
    { t: "note", text: "Examutor is not affiliated with or endorsed by the College Board. Official scores come only from the official test." },
    { t: "h2", text: "How to use scores sensibly" },
    { t: "ul", items: [
      "Look at the two section scores separately. They tell you where to spend study time.",
      "Compare mocks to each other, under the same conditions, rather than to a number from a friend.",
      "Expect some wobble from one test to the next. One test day is a sample of your ability, not a measurement of it.",
    ] },
    { t: "p", text: "Next, [set a target score](/blog/choosing-a-target-sat-score) from the colleges you actually care about, so the number has a purpose." },
  ],
  sources: [
    { label: "College Board: how scores are calculated", url: "https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated" },
    { label: "College Board: SAT test structure", url: "https://satsuite.collegeboard.org/sat/whats-on-the-test/structure" },
  ],
  related: ["choosing-a-target-sat-score", "digital-sat-format", "sat-study-plan-8-weeks"],
  cta: { label: "Take a free starting check", href: "/sign-up" },
};
