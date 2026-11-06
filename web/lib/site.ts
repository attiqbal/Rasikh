// One place for the public site's address and name, used by metadata, the sitemap, robots and
// structured data. Set NEXT_PUBLIC_SITE_URL to change the address (for example on a test server).
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "https://examutor.com").replace(/\/$/, "");
export const SITE_NAME = "Examutor";
export const SITE_TAGLINE = "Online testing and tuition";
export const SITE_DESCRIPTION =
  "Practice tests, adaptive mock exams, step-by-step lessons, 200+ short videos and a built-in tutor in one place. Starting with the Digital SAT. Free to start.";

/** The public pages search engines and AI agents may read: path, how often it changes, importance. */
export const PUBLIC_PAGES: { path: string; changeFrequency: "weekly" | "monthly"; priority: number }[] = [
  { path: "/", changeFrequency: "weekly", priority: 1 },
  { path: "/courses", changeFrequency: "monthly", priority: 0.8 },
  { path: "/courses/sat", changeFrequency: "weekly", priority: 0.9 },
  { path: "/how-it-works", changeFrequency: "monthly", priority: 0.7 },
  { path: "/packages", changeFrequency: "monthly", priority: 0.7 },
  { path: "/faq", changeFrequency: "monthly", priority: 0.6 },
  { path: "/about", changeFrequency: "monthly", priority: 0.5 },
];
