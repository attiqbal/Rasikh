import type { BlogPost } from "../blog.ts";

export const post: BlogPost = {
  slug: "cfa-level-1-at-a-glance",
  title: "CFA Level I at a glance: format, calculators and pass or fail",
  metaTitle: "CFA Level I format, calculators and pass or fail",
  description: "A short guide to CFA Level I: 180 three-option questions in two 135-minute sessions, the two allowed calculator families, and how a pass or fail result works.",
  exam: "cfa",
  audience: "Candidates planning the first CFA exam",
  published: "2026-12-03",
  updated: "2026-12-03",
  keyPoints: [
    "Level I has 180 multiple-choice questions with three answer options, in two sessions of 135 minutes each.",
    "Only certain calculators are allowed: the TI BA II Plus (and Professional) and the HP 12C family.",
    "The result is pass or fail against a minimum passing score, not a ranking against other candidates.",
    "Examutor does not yet offer a CFA course; this guide and our free financial calculator are what we have today.",
  ],
  blocks: [
    { t: "p", text: "The CFA programme has three levels. Level I is the first and is the widest: it covers a broad range of investment topics at a foundational level. Here is what is useful to know before you plan your study time." },
    { t: "h2", text: "The exam" },
    { t: "table", head: ["Detail", "Level I"], rows: [
      ["Questions", "180, each with three answer options"],
      ["Sessions", "Two, of 135 minutes each"],
      ["Marking", "Each question carries equal weight, with no penalty for wrong answers"],
    ] },
    { t: "p", text: "Because there is no penalty for wrong answers, never leave a question blank. If you must guess, guess." },
    { t: "h2", text: "Pass or fail" },
    { t: "p", text: "CFA results are pass or fail against a minimum passing score. This is based on a standard, not a curve, so your result does not depend on how other candidates performed in the same sitting. Topic-level feedback is given only in broad bands." },
    { t: "h2", text: "Calculators" },
    { t: "p", text: "Only approved calculators are allowed: the Texas Instruments BA II Plus (including the Professional) and the Hewlett Packard 12C family. You should practise with yours until the time-value-of-money, cash-flow and statistics keys are automatic, because a lot of marks hinge on speed with them." },
    { t: "p", text: "If you do not have a calculator to hand, our free [financial calculator](/tools/financial-calculator) covers time value of money, cash flows, bonds, loans and statistics in your browser. It is a practice aid and is not a replacement for the approved device on exam day." },
    { t: "h2", text: "How to plan" },
    { t: "ol", items: [
      "Check the current curriculum and exam dates on the CFA Institute site, since both change from year to year.",
      "Work backwards from your exam date and split the topics by their published weights.",
      "Practise questions early and often. Reading alone does not prepare you for exam-style items.",
      "Leave the last weeks for full mock exams and review.",
    ] },
    { t: "note", text: "CFA and Chartered Financial Analyst are registered trademarks owned by CFA Institute. CFA Institute does not endorse, promote or warrant the accuracy or quality of Examutor. Confirm all rules with CFA Institute." },
  ],
  sources: [],
  related: ["learn-from-your-mistakes", "gre-or-gmat", "digital-sat-format"],
  cta: { label: "Open the free financial calculator", href: "/tools/financial-calculator" },
};
