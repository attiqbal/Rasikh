// Shapes and calls for the national view API (Rasikh WS10, backend module app/modules/national).
// The demo routes serve synthetic releases only (fictional schools, generated results). Every
// figure is an aggregate: no pupil, class or teacher ever reaches these pages.

export type Bi = { en: string; ar: string };
export type Figure = {
  breakdown: "nation" | "region" | "curriculum" | "voucher" | "school_type" | "school";
  value: string | null;
  label: Bi | null;
  grade: number | null;
  track: "native" | "additional" | null;
  standard_id: string | null;
  hidden: "pupils" | "schools" | "secondary" | null;
  schools: number | null;
  pupils: number | null;
  roster: number | null;
  sat: number | null;
  participation: number | null;
  low_participation: boolean;
  mean: number | null;
  lower: number | null;
  upper: number | null;
  reaching: number | null;
  reaching_lower: number | null;
  reaching_upper: number | null;
  integrity: Record<string, number> | null;
};
export type Standard = { code: string; grade: number; title_ar: string; title_en: string | null; provenance: string; text_status: string };
export type Change = { change: number; lower: number | null; upper: number | null; equating: "none" };
export type Direction = "rising" | "flat" | "falling" | null;
export type ReleaseHeader = {
  id: string;
  data_kind: "real" | "synthetic";
  synthetic: boolean;
  banner: Bi | null;
  subject: string;
  period: Bi;
  version: number;
  method_version: string;
  gaps_version: string;
  settings: Record<string, number | boolean>;
  schools_included: number;
  schools_left_out: Record<string, number>;
  equating: "none";
  equating_note: Bi;
};
export type Pointer = { kind: string; of?: number; weak?: string[] };
export type Gap = {
  id: string;
  order: number;
  kind: "weak_standard" | "curriculum_gap" | "region_gap" | "voucher_gap" | "track_gap" | "flat_region" | "falling_region";
  where: { breakdown: string; value: string | null; grade: number | null; track: string | null; standard_id: string | null };
  figure: { reaching: number | null; reaching_lower: number | null; reaching_upper: number | null; pupils: number; schools: number };
  compared_with: Gap["figure"] | null;
  size: number;
  pupils: number;
  pupils_affected: number;
  certainty: "clear" | "borderline";
  pointers: Pointer[];
  levers: string[];
  standard: Standard | null;
  label: Bi | null;
  trend?: { before: number; change: number; widening: boolean } | null;
  changes?: (Change | null)[];
};
export type Lever = { id: string; title_en: string; title_ar: string; detail_en: string; detail_ar: string; applies_to: string[]; rasikh_can_supply: boolean };
export type Overview = {
  release: ReleaseHeader;
  scope: "nation" | "region";
  grade: number | null;
  grades: number[];
  headline: Figure[];
  tracks: Figure[];
  breakdowns: Record<"region" | "curriculum" | "voucher" | "school_type", Figure[]>;
  standards: (Figure & { standard: Standard | null })[];
  trend: { release_id: string; period: Bi; figure: Figure | null; change?: Change | null; direction?: Direction }[];
  gaps: Gap[];
  levers: Lever[];
  labels: { regions: Record<string, Bi> };
};
export type RegionView = {
  release: ReleaseHeader;
  region: { id: string; label: Bi };
  grade: number | null;
  figure: Figure | null;
  nation: Figure | null;
  change: Change | null;
  direction: Direction;
  tracks: Figure[];
  grades: Figure[];
  standards: (Figure & { standard: Standard | null; nation: Figure | null; weak: boolean })[];
  schools: (Figure & { change: Change | null; direction: Direction })[] | null;
  levers: Lever[];
};

/** A share as a whole percentage ("62%"), or a dash when hidden or missing. */
export function pct(x: number | null | undefined): string {
  return x === null || x === undefined ? "–" : `${Math.round(x * 100)}%`;
}

/** A range as "55–68%", or "" when there is no range. */
export function range(lo: number | null | undefined, hi: number | null | undefined): string {
  if (lo === null || lo === undefined || hi === null || hi === undefined) return "";
  return `${Math.round(lo * 100)}–${Math.round(hi * 100)}%`;
}

/** A change in percentage points with its sign ("+4 pts" / "−3 pts"). */
export function points(x: number | null | undefined): string {
  if (x === null || x === undefined) return "–";
  const n = Math.round(x * 100);
  return `${n > 0 ? "+" : n < 0 ? "−" : "±"}${Math.abs(n)}`;
}

/** The figure's label in the page's language, falling back to the value. */
export function labelOf(f: { label: Bi | null; value: string | null }, locale: "en" | "ar"): string {
  return f.label ? f.label[locale] || f.label.en : (f.value ?? "");
}

/** Clamp a share to [0, 1] for drawing. */
export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
