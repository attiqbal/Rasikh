import type { BlogPost } from "../blog.ts";

export const post: BlogPost = {
  slug: "sat-time-per-question",
  title: "How much time you get per question on the Digital SAT",
  metaTitle: "Digital SAT time per question: a pacing guide",
  description: "Reading and Writing gives about 71 seconds a question and Math about 95. Here is the arithmetic, and how to use it to pace each module.",
  exam: "sat",
  audience: "Students whose practice scores drop because they run out of time",
  published: "2026-12-03",
  updated: "2026-12-03",
  keyPoints: [
    "Reading and Writing: 32 minutes for 27 questions, about 71 seconds each.",
    "Math: 35 minutes for 22 questions, about 95 seconds each.",
    "These averages include time to read, think, answer and, if you want, review. Easy questions should take less so hard ones can take more.",
    "Pace each module on its own, because you cannot carry spare time from one module to the next.",
  ],
  blocks: [
    { t: "p", text: "Most students who say they \"ran out of time\" on the SAT were not slow at every question. They spent far too long on two or three. Knowing your per-question budget makes that visible while you still have time to react." },
    { t: "h2", text: "The arithmetic" },
    { t: "table", head: ["Module", "Questions", "Minutes", "Average per question"], rows: [
      ["Reading and Writing (each of 2)", "27", "32", "about 71 seconds"],
      ["Math (each of 2)", "22", "35", "about 95 seconds"],
    ] },
    { t: "p", text: "These come straight from the official structure: 32 minutes divided by 27 questions is 1.19 minutes, and 35 divided by 22 is 1.59 minutes. They are averages. No question needs exactly 71 or 95 seconds." },
    { t: "h2", text: "Turn the average into checkpoints" },
    { t: "p", text: "A running clock is hard to read while you are thinking. Checkpoints are easier. In a 27-question Reading and Writing module, aim to be around question 9 with about 21 minutes left and around question 18 with about 11 minutes left. In a 22-question Math module, aim for roughly question 7 at 24 minutes remaining and question 14 at 13 minutes remaining. Those are guides, not rules; the point is to notice early if you are falling behind." },
    { t: "h2", text: "Where the saved time comes from" },
    { t: "ul", items: [
      "**Quick questions.** A word-in-context question or a punctuation question often takes under 40 seconds if you know the rule. That banks time for harder items.",
      "**Early guesses.** If a Math question needs more than about two minutes and you have no plan, pick your best option, mark it for review and move on. You can come back if time is left.",
      "**No second reading.** Read a passage once with the question in mind rather than twice from the top.",
    ] },
    { t: "h2", text: "Why not rush the first module?" },
    { t: "p", text: "Your result on the first module of each section decides how hard the second one is. A careless first module can quietly limit the questions you see next. Treat module one as the one to protect, and use your checkpoints to stay calm rather than to sprint." },
    { t: "h2", text: "How to practice pacing" },
    { t: "ol", items: [
      "Do 10-question sets with a timer set to your per-question average.",
      "Write down, for every miss, whether it was a knowledge gap, a careless slip or a time problem. [An error log](/blog/learn-from-your-mistakes) shows how.",
      "Take a full timed mock every week or two, so the pace feels normal by test day.",
    ] },
    { t: "note", text: "Averages assume all questions count. Two questions in each module are unscored trial questions that look the same as the rest, so you cannot skip them on purpose." },
  ],
  sources: [{ label: "College Board: SAT test structure", url: "https://satsuite.collegeboard.org/sat/whats-on-the-test/structure" }],
  related: ["digital-sat-format", "learn-from-your-mistakes", "sat-study-plan-8-weeks"],
  cta: { label: "Try a timed practice set", href: "/sign-up" },
};
