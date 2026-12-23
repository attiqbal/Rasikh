// What search engines and AI agents read about the public site: the site address, the public
// pages (for sitemap.xml, robots.txt and canonical links), the shared FAQ, the JSON-LD blocks and
// /llms.txt. Pure functions, tested in site.test.ts. See docs/product/SEO.md.
//
// Rules (CLAUDE.md invariant 9): no official-score claims, no College Board affiliation, no
// ratings or reviews we do not have. Every claim here must also be true on the page itself.
import type { Metadata } from "next";
import { catalogue, courseHasVideos, courseHref, exams, liveExams, outlineOf } from "./catalogue.ts";
import { legalDocs, legalHref } from "./legal.ts";
import { sectionName } from "./sections.ts";
import { EXAM_LABEL, plain, readMinutes, type BlogPost } from "./blog.ts";
import { POSTS, postHref } from "./blog-data.ts";

/** The public address. EXAMUTOR_SITE_URL overrides it (a staging host, say); no trailing slash. */
export const SITE_URL = (process.env.EXAMUTOR_SITE_URL || "https://examutor.com").replace(/\/+$/, "");
/** The company that runs Rasikh (Companies House, England and Wales). */
export const OPERATOR = { name: "Maiz AI Ltd", number: "17579512" } as const;
export const SITE_NAME = "Rasikh";
export const SITE_TAGLINE = "Learning that takes root";
export const SITE_DESCRIPTION =
  "Lessons, practice, supervised checks and clear reports for schools in Qatar, in Arabic and English. Teachers lead, families follow along, and every pupil can see their next step.";
export const DISCLAIMER =
  "SAT is a trademark registered by the College Board, GRE is a registered trademark of ETS and GMAT is a trademark of GMAC. None of them is affiliated with or endorses Rasikh. Mock results are Rasikh estimates, not official scores.";

export const abs = (path: string) => (path === "/" ? `${SITE_URL}/` : `${SITE_URL}${path}`);

export type PublicPage = { path: string; title: string; summary: string; priority: number; lastModified?: string };

/** Every page a crawler may index, in menu order. A new public page goes here and in SITEMAP.md. */
export const PUBLIC_PAGES: PublicPage[] = [
  { path: "/", title: "Home", summary: "What Rasikh does for pupils, teachers, families and school leaders, what it promises, and how each person gets in.", priority: 1 },
  { path: "/help", title: "Help", summary: "Who to ask when you cannot sign in, cannot see your child or classes, or are worried about someone.", priority: 0.6 },
  { path: "/exam-prep", title: "Exam preparation", summary: "The SAT, GRE and GMAT courses, and a free try-out of practice, lessons and mocks.", priority: 0.8 },
  { path: "/courses", title: "Courses", summary: "Every exam course, live and coming next.", priority: 0.8 },
  ...liveExams.map((e) => ({
    path: courseHref(e.id),
    title: `${e.name} course`,
    summary: `${e.tagline} Test format, every skill with its lesson${courseHasVideos(e.id) ? " and videos" : ""}, and the mock exams.`,
    priority: 0.9,
  })),
  { path: "/how-it-works", title: "How it works", summary: "The test, learn, practise, re-test loop, the four app tabs, our promises and the FAQ.", priority: 0.7 },
  { path: "/why-examutor", title: "Why Rasikh", summary: "What students dislike about test prep, and what Rasikh does instead, plus what we do not have yet.", priority: 0.6 },
  { path: "/packages", title: "Packages and prices", summary: "What is free, the Sprint, Prep and Mastery study plans, the AI tutor add-on and voucher codes.", priority: 0.7 },
  { path: "/blog", title: "Study guides", summary: "Original guides to the Digital SAT, GRE, GMAT and CFA: test formats, timing, scores, common mistakes and study plans.", priority: 0.7 },
  ...POSTS.map((p) => ({ path: postHref(p.slug), title: p.title, summary: p.description, priority: 0.6, lastModified: p.updated })),
  { path: "/tools/financial-calculator", title: "Free financial calculator", summary: "Time value of money, cash flows, bonds, loans and statistics in your browser. No sign-up.", priority: 0.5 },
  { path: "/about", title: "About", summary: "Who the exam preparation courses are for and why they exist.", priority: 0.5 },
  { path: "/contact", title: "Contact", summary: "How to reach Rasikh support and the privacy team, and what to include so we can help.", priority: 0.4 },
  { path: "/sign-up", title: "Create an account", summary: "For parents and staff whose school uses Rasikh, and for learners preparing for an exam.", priority: 0.4 },
  { path: "/legal", title: "Legal", summary: "Terms of service, privacy policy, cookie notice and the other documents that cover an account.", priority: 0.3 },
  ...legalDocs.map((d) => ({ path: legalHref(d.slug), title: d.title, summary: d.summary, priority: 0.2 })),
];

/** Paths crawlers must not index: the signed-in app, the API and one-time email links. */
export const PRIVATE_PATHS = ["/app/", "/api/", "/consent/", "/reset-password", "/verify-email", "/sign-in", "/join", "/auth/", "/videos/", "/offline"];

/**
 * Per-page title, description, canonical link and share card. `title` is the page's own name;
 * the layout's template adds " | Rasikh". The share image is app/opengraph-image.tsx.
 */
export function pageMeta(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    // The share card is named here because an openGraph object on a page replaces the image the
    // root layout would otherwise pass down. A segment's own opengraph-image file still wins.
    openGraph: { type: "website", siteName: SITE_NAME, url: path, title: `${title} | ${SITE_NAME}`, description, locale: "en_US", images: [{ url: "/opengraph-image", width: 1200, height: 630, alt: `${SITE_NAME}: ${SITE_TAGLINE}` }] },
    twitter: { card: "summary_large_image", title: `${title} | ${SITE_NAME}`, description, images: ["/opengraph-image"] },
  };
}

/** For pages that must stay out of search results (sign-in, email links, the app). */
export const NO_INDEX: Metadata["robots"] = { index: false, follow: false };

export type Faq = { q: string; a: string };

/** General questions, shown on How it works and marked up as FAQPage there. */
export const FAQS: Faq[] = [
  {
    q: "What is Rasikh's exam preparation?",
    a: "Online testing and tuition, separate from Rasikh for schools. You take practice tests and mock exams, learn from lessons, videos and a tutor, and follow a plan that adapts to your results. Courses are open for the Digital SAT, the GRE General Test and the GMAT Focus Edition.",
  },
  {
    q: "What can I use for free?",
    a: "Signing up is free and includes the starting check, practice questions with explanations, lessons, videos and mock exams, so you can see how it works before choosing a study plan.",
  },
  {
    q: "I am under 18. Can I use Rasikh?",
    a: "Yes, from age 13. A parent or guardian signs up on a family account, adds you with your email address and gives consent by email. You then get your own sign-in link and choose a password. Ask them to open the sign-up page and choose the parent option.",
  },
  {
    q: "How much do study plans cost?",
    a: "Study plans are one payment, never a subscription: Sprint (30 days), Prep (3 months) and Mastery (6 months), each with a few weeks of extra access to finish. The Packages page has the prices. A parent or guardian pays for students aged 13 to 17.",
  },
  {
    q: "Can I follow my child's progress?",
    a: "Yes. Sign up as a parent, add each child and confirm by email. Your family dashboard shows each child's streak, skills and study plan, and you choose settings such as the AI tutor for each one.",
  },
  {
    q: "Is this the official test?",
    a: "No. Rasikh is an independent practice service and is not affiliated with or endorsed by the College Board (SAT), ETS (GRE) or GMAC (GMAT). Our mock results are Rasikh estimates, not official scores.",
  },
  {
    q: "Who writes the questions and lessons?",
    a: "Every question and lesson is original, developed from careful research into the real test and cross-examined by independent reviews before it reaches you. Marking, timers and scores come from fixed, checked rules on our server, never from an AI.",
  },
  {
    q: "Can I use it on my phone?",
    a: "Yes. Practice, lessons, videos, your plan and your progress are built for phones first. Full mocks run best on a laptop or tablet, just like test day.",
  },
];

type Json = Record<string, unknown>;

const ORG_ID = `${SITE_URL}/#organization`;

/** Organization and WebSite, on the home page. */
export function siteJsonLd(): Json {
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "EducationalOrganization",
        "@id": ORG_ID,
        name: SITE_NAME,
        url: abs("/"),
        legalName: OPERATOR.name,
        description: SITE_DESCRIPTION,
        logo: abs("/icons/icon-512.png"),
        contactPoint: { "@type": "ContactPoint", contactType: "customer support", email: "support@examutor.com", availableLanguage: "English" },
      },
      {
        "@type": "WebSite",
        "@id": `${SITE_URL}/#website`,
        name: SITE_NAME,
        url: abs("/"),
        description: SITE_DESCRIPTION,
        inLanguage: ["ar", "en"],
        publisher: { "@id": ORG_ID },
      },
    ],
  };
}

/** A live course as schema.org Course. The provider is us; the exam owner is never named as one. */
export function courseJsonLd(examId: string): Json {
  const exam = exams.find((e) => e.id === examId);
  if (!exam) throw new Error(`unknown exam ${examId}`);
  // The SAT's outline is the catalogue itself; other live courses carry their own.
  const outline = outlineOf(exam.id);
  const totals = outline?.totals ?? catalogue.totals;
  const teaches = outline
    ? outline.sections.flatMap((s) => s.domains.map((d) => `${sectionName(s.id)}: ${d.name}`))
    : catalogue.sections.flatMap((s) => s.domains.map((d) => `${s.name}: ${d.name}`));
  const extras = outline ? "practice questions" : "short videos and practice questions";
  return {
    "@context": "https://schema.org",
    "@type": "Course",
    "@id": `${abs(courseHref(exam.id))}#course`,
    name: `${exam.name} preparation course`,
    description: `${exam.tagline} ${totals.skills} skills, each with a step-by-step lesson, ${extras}, plus timed mock exams. ${exam.disclaimer}`,
    url: abs(courseHref(exam.id)),
    inLanguage: "en",
    isAccessibleForFree: true,
    educationalLevel: exam.id === "sat" ? "High school" : "Graduate admissions",
    audience: { "@type": "EducationalAudience", educationalRole: "student", audienceType: exam.audience },
    teaches,
    provider: { "@type": "EducationalOrganization", "@id": ORG_ID, name: SITE_NAME, url: abs("/") },
    hasCourseInstance: { "@type": "CourseInstance", courseMode: "online" },
    offers: { "@type": "Offer", category: "Free", price: 0, priceCurrency: "USD", url: abs("/sign-up") },
  };
}

export function faqJsonLd(faqs: Faq[]): Json {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
  };
}

/** BreadcrumbList for an interior page. The last item is the page itself. */
export function breadcrumbJsonLd(trail: { name: string; path: string }[]): Json {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: trail.map((t, i) => ({ "@type": "ListItem", position: i + 1, name: t.name, item: abs(t.path) })),
  };
}

/** The free financial calculator as a WebApplication (free, runs in the browser, no ratings). */
export function calculatorJsonLd(): Json {
  return {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: "Rasikh financial calculator",
    url: abs("/tools/financial-calculator"),
    description: "Time value of money, cash flows (NPV and IRR), bonds, loans and statistics in your browser. Free, no sign-up.",
    applicationCategory: "FinanceApplication",
    operatingSystem: "Any",
    browserRequirements: "Requires JavaScript",
    inLanguage: "en",
    isAccessibleForFree: true,
    offers: { "@type": "Offer", price: 0, priceCurrency: "USD" },
    publisher: { "@id": ORG_ID },
  };
}

/** Title, description, canonical and an article share card for one blog post. */
export function blogMeta(post: BlogPost): Metadata {
  const path = postHref(post.slug);
  const base = pageMeta(path, post.metaTitle, post.description);
  // No image here: the post's own opengraph-image file is its share card.
  const { images: _og, ...openGraph } = base.openGraph ?? {};
  const { images: _tw, ...twitter } = base.twitter ?? {};
  return {
    ...base,
    twitter,
    authors: [{ name: SITE_NAME, url: abs("/about") }],
    openGraph: {
      ...openGraph,
      type: "article",
      publishedTime: post.published,
      modifiedTime: post.updated,
      section: EXAM_LABEL[post.exam],
      authors: [SITE_NAME],
    },
  };
}

/**
 * BlogPosting for one post. The author is the organisation (no invented writer), and there are no
 * ratings, reviews or claims beyond the text of the post itself.
 */
export function blogPostJsonLd(post: BlogPost): Json {
  const url = abs(postHref(post.slug));
  return {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "@id": `${url}#post`,
    headline: post.title,
    description: post.description,
    url,
    mainEntityOfPage: url,
    datePublished: post.published,
    dateModified: post.updated,
    inLanguage: "en",
    articleSection: EXAM_LABEL[post.exam],
    timeRequired: `PT${readMinutes(post)}M`,
    author: { "@type": "Organization", "@id": ORG_ID, name: SITE_NAME, url: abs("/") },
    publisher: { "@type": "Organization", "@id": ORG_ID, name: SITE_NAME, url: abs("/") },
    isAccessibleForFree: true,
    citation: post.sources.map((s) => ({ "@type": "WebPage", name: s.label, url: s.url })),
  };
}

/** The blog index as a Blog with its posts. */
export function blogIndexJsonLd(): Json {
  return {
    "@context": "https://schema.org",
    "@type": "Blog",
    "@id": `${abs("/blog")}#blog`,
    name: `${SITE_NAME} study guides`,
    url: abs("/blog"),
    inLanguage: "en",
    publisher: { "@id": ORG_ID },
    blogPost: POSTS.map((p) => ({ "@type": "BlogPosting", headline: p.title, url: abs(postHref(p.slug)), datePublished: p.published })),
  };
}

/** Safe to put inside a <script type="application/ld+json">: no "</script>" can close it early. */
export const jsonLdString = (data: Json) => JSON.stringify(data).replace(/</g, "\\u003c");

/**
 * /llms.txt (llmstxt.org): a plain Markdown map of the public site for AI agents and assistants.
 * Built from the same catalogue the pages use, so the numbers always agree with the pages.
 */
export function llmsTxt(): string {
  const { totals, sections, plans, path } = catalogue;
  const lines: string[] = [];
  lines.push(`# ${SITE_NAME}`, "");
  lines.push(`> ${SITE_TAGLINE}. ${SITE_DESCRIPTION}`, "");
  lines.push(
    "Rasikh is a learning service for schools in Qatar. Pupils, families and staff get in through their school. It also has separate exam preparation courses, which most of this file describes. In those courses, every question and lesson is original, developed from careful research into the real test and cross-examined by independent reviews before release. Marking, timers and scores come from fixed, checked rules on our server, never from an AI. Exam preparation students are 13 or older; a parent or guardian consents for students aged 13 to 17.",
    "",
    DISCLAIMER,
    "",
  );
  lines.push("## Pages", "");
  for (const p of PUBLIC_PAGES) if (!p.path.startsWith("/blog/")) lines.push(`- [${p.title}](${abs(p.path)}): ${p.summary}`);
  lines.push("");
  lines.push("## Study guides (blog)", "");
  lines.push("Original, plain-language guides. Exam facts come from the exam owners' public pages, which each guide links; practice scores are always labelled estimates.", "");
  for (const p of POSTS) lines.push(`- [${p.title}](${abs(postHref(p.slug))}) (${EXAM_LABEL[p.exam]}): ${plain(p.keyPoints[0])}`);
  lines.push("");
  lines.push("## Courses", "");
  for (const e of exams) {
    const state = e.status === "live" ? "available now" : "planned";
    const link = e.status === "live" ? `[${e.name}](${abs(courseHref(e.id))})` : e.name;
    lines.push(`- ${link} (${state}): ${e.tagline} Score scale: ${e.score_label}.`);
  }
  lines.push("");
  const sat = liveExams[0];
  if (sat) {
    lines.push(`## ${sat.name} course outline`, "");
    lines.push(`${totals.skills} skills, ${totals.lessons} lessons and ${totals.videos} short videos.`, "");
    for (const s of sections) {
      lines.push(`- ${s.name}: ${s.modules} modules, ${s.questions} questions, ${s.minutes} minutes.`);
      for (const d of s.domains) lines.push(`  - ${d.name}: ${d.skills.map((k) => k.name).join("; ")}.`);
    }
    lines.push("");
    lines.push("Learning path (Learn tab), in teaching order:", "");
    for (const subj of path.subjects) {
      lines.push(`- ${subj.name}: ${subj.units.map((u) => u.title).join(", ")}.`);
    }
    lines.push("", `Exam guide (Mock tab), ${path.exam_guide.title}: ${path.exam_guide.summary}`);
    lines.push("");
  }
  for (const e of liveExams.slice(1)) {
    const o = outlineOf(e.id);
    if (!o) continue;
    lines.push(`## ${e.name} course outline`, "");
    lines.push(`${o.totals.skills} skills and ${o.totals.lessons} lessons.`, "");
    for (const sec of o.sections) {
      lines.push(`- ${sectionName(sec.id)}: ${sec.questions ? `${sec.questions} questions, ` : ""}${sec.minutes} minutes.`);
      for (const d of sec.domains) lines.push(`  - ${d.name}: ${d.skills.map((k) => k.lesson?.title ?? k.name).join("; ")}.`);
    }
    lines.push("");
  }
  lines.push("## What you get", "");
  lines.push(
    "- Free: starting check, practice questions with explanations, lessons, short videos (SAT now, GRE and GMAT later), timed adaptive mock exams with a results breakdown, skill map, flashcards and the built-in tutor.",
    `- Study plans (one payment, never a subscription): ${plans.map((p) => p.title).join(", ")}. A day-by-day plan to the test date that re-plans when a day is missed. Prices are on [Packages](${abs("/packages")}).`,
    "- AI tutor add-on: hints and walk-throughs of reviewed explanations. It never decides answers or scores and is off during mock exams.",
    "- Parents: a family dashboard with each child's streak, skills and plan.",
    "",
  );
  lines.push("## FAQ", "");
  for (const f of FAQS) lines.push(`### ${f.q}`, "", f.a, "");
  lines.push("## Not for crawling", "");
  lines.push("The signed-in app (/app/), the API and email links are private to each account. Please do not crawl them.", "");
  return lines.join("\n");
}
