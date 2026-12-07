// Packages on sale, as the server reports them (GET /api/v1/packages). The owner edits them in
// Admin. Signed-out pages read them on the server; if the API cannot be reached they fall back to
// the launch list below, which matches the seed in backend migration 0013 (docs/product/PRICING.md).

export type PackageKind = "free" | "plan" | "addon";
export type SitePackage = {
  id: string;
  kind: PackageKind;
  name: string;
  label: string;
  summary: string;
  price_cents: number;
  access_days: number | null;
  features: string[];
  bullets: string[];
  highlight: boolean;
  active: boolean;
  sort: number;
};

const p = (
  id: string, kind: PackageKind, name: string, label: string, summary: string, price_cents: number,
  access_days: number | null, features: string[], bullets: string[], sort: number, highlight = false,
): SitePackage => ({ id, kind, name, label, summary, price_cents, access_days, features, bullets, highlight, active: true, sort });

export const LAUNCH_PACKAGES: SitePackage[] = [
  p("free", "free", "Free starter", "Try it", "No card needed", 0, null, [], [
    "Every practice question, with explanations", "All lessons and videos",
    "Skill map, flashcards and the trap guide", "Starting check and full mock exams", "Built-in tutor",
  ], 0),
  p("sprint", "plan", "Sprint", "30-day crash course", "For a test about a month away", 3900, 45, ["study_plan:sprint"], [
    "A day-by-day plan to your test date", "4 full mocks at the right moments", "Catch-up list when you miss a day", "45 days of access",
  ], 1),
  p("prep", "plan", "Prep", "Most popular", "The 3-month course", 9900, 120, ["study_plan:prep"], [
    "A day-by-day plan to your test date", "5 full mocks at the right moments", "Every skill taught, practised and re-tested",
    "Catch-up list when you miss a day", "4 months of access",
  ], 2, true),
  p("mastery", "plan", "Mastery", "Best value", "The 6-month course", 15900, 240, ["study_plan:mastery"], [
    "A day-by-day plan to your test date", "7 full mocks at the right moments", "Every skill built from the ground up",
    "Catch-up list when you miss a day", "8 months of access",
  ], 3),
  p("ai_month", "addon", "AI tutor, 1 month", "", "Up to 300 AI replies a month", 900, 30, ["ai_tutor"], ["Never renews by itself"], 10),
  p("ai_sprint", "addon", "AI tutor with Sprint", "", "For the whole Sprint plan", 1200, 45, ["ai_tutor"], ["Up to 300 AI replies a month"], 11),
  p("ai_prep", "addon", "AI tutor with Prep", "", "For the whole Prep plan", 2900, 120, ["ai_tutor"], ["Up to 300 AI replies a month"], 12),
  p("ai_mastery", "addon", "AI tutor with Mastery", "", "For the whole Mastery plan", 4900, 240, ["ai_tutor"], ["Up to 300 AI replies a month"], 13),
];

/** The percent in docs/product/PRICING.md; the owner changes it in Admin (0 switches it off). */
export const LAUNCH_SIBLINGS_PERCENT = 30;

/** Server-side: the live list and the siblings discount from the API, refreshed every minute; the
 *  launch values if it is down. */
export async function loadOffer(): Promise<{ packages: SitePackage[]; siblingsPercent: number }> {
  const api = process.env.EXAMUTOR_API_URL ?? "http://localhost:8000";
  try {
    const res = await fetch(`${api}/api/v1/packages`, { next: { revalidate: 60 }, signal: AbortSignal.timeout(3000) });
    if (!res.ok) throw new Error(String(res.status));
    const data = (await res.json()) as { packages: SitePackage[]; siblings_discount_percent?: number };
    return {
      packages: data.packages.length ? data.packages : LAUNCH_PACKAGES,
      siblingsPercent: data.siblings_discount_percent ?? LAUNCH_SIBLINGS_PERCENT,
    };
  } catch {
    return { packages: LAUNCH_PACKAGES, siblingsPercent: LAUNCH_SIBLINGS_PERCENT };
  }
}

export async function loadPackages(): Promise<SitePackage[]> {
  return (await loadOffer()).packages;
}

/** "39", "9.50" */
export function price(cents: number): string {
  return cents % 100 === 0 ? String(cents / 100) : (cents / 100).toFixed(2);
}

/** "USD 39" */
export function usd(cents: number): string {
  return `USD ${price(cents)}`;
}

/** "45 days", "4 months", "8 months", "1 month" */
export function accessLength(days: number | null): string {
  if (days === null) return "always";
  if (days >= 60 && days % 30 === 0) return `${days / 30} months`;
  if (days === 30) return "1 month";
  return `${days} days`;
}

/** Length of each study plan in days. The plan is what you buy; access runs a little longer so a missed week does not cost you the end. */
const PLAN_DAYS: Record<string, number> = { "study_plan:sprint": 30, "study_plan:prep": 90, "study_plan:mastery": 180 };

export function planDays(pkg: SitePackage): number | null {
  for (const f of pkg.features) if (PLAN_DAYS[f]) return PLAN_DAYS[f];
  return null;
}

export function accessLine(pkg: SitePackage): string {
  if (pkg.kind === "free") return "Free for as long as you like";
  const plan = planDays(pkg);
  if (plan && pkg.access_days && pkg.access_days > plan) {
    return `One payment. The plan runs ${plan === 30 ? "30 days" : accessLength(plan)}, and you keep access for ${accessLength(pkg.access_days)} so you can catch up. Never renews by itself.`;
  }
  return `One payment for ${accessLength(pkg.access_days)} of access. Never renews by itself.`;
}

type Tr = (key: string, vars?: Record<string, string | number>) => string;

/** accessLine in the reader's language (pkgs.line.* and pkgs.length.* messages). */
export function accessLineT(pkg: SitePackage, t: Tr): string {
  const len = (days: number | null, exactDays = false) => {
    const l = exactDays && days ? { key: "days", n: days } : accessLengthKey(days);
    return t(`pkgs.length.${l.key}`, { n: l.n });
  };
  if (pkg.kind === "free") return t("pkgs.line.free");
  const plan = planDays(pkg);
  if (plan && pkg.access_days && pkg.access_days > plan) {
    return t("pkgs.line.plan", { plan: len(plan, plan === 30), access: len(pkg.access_days) });
  }
  return t("pkgs.line.once", { access: len(pkg.access_days) });
}

/** Card bullets without the "4 months of access" line the access sentence already says. */
export function cardBullets(pkg: SitePackage): string[] {
  return pkg.bullets
    .filter((b) => !/of access$/i.test(b))
    .map((b) => b.replace(/^(\d+) full mocks at the right moments$/i, "$1 mocks scheduled for you"));
}

/** accessLength as a message (packages.length.*): which unit, and how many. */
export function accessLengthKey(days: number | null): { key: "always" | "months" | "month" | "days"; n: number } {
  if (days === null) return { key: "always", n: 0 };
  if (days >= 60 && days % 30 === 0) return { key: "months", n: days / 30 };
  if (days === 30) return { key: "month", n: 1 };
  return { key: "days", n: days };
}
