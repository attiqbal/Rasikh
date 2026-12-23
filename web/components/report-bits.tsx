"use client";

// Pieces shared by the report screens (Rasikh WS5): the header every report carries (period,
// version, method, stamps) and a row of class or school figures. Figures are shares of standards
// met with their uncertainty range; small groups are flagged, never hidden silently.

import { useLocale, useT } from "@/components/i18n-provider";
import { Note } from "@/components/rasikh";
import { useSubjectName } from "@/components/subject-picker";

export type Figures = {
  roster: number; sat: number; pupils_with_result: number; participation: number | null; mean_share: number | null;
  range: [number | null, number | null]; below_minimum: number; small_group: boolean;
};

const pct = (x: number | null | undefined) => (x === null || x === undefined ? "–" : `${Math.round(x * 100)}%`);

export function ReportHeader({ h }: { h: Record<string, unknown> }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const period = h.period as { name_en: string; name_ar: string } | undefined;
  return (
    <div className="flex flex-col gap-2">
      {typeof h.subject === "string" && <h3 className="text-xl font-semibold text-heading">{subjectName(h.subject)}</h3>}
      <p className="text-sm text-muted-foreground">
        {t("rasikh.reports.headerLine", {
          period: period ? (locale === "ar" ? period.name_ar : period.name_en) : "",
          year: String(h.school_year ?? ""), version: String(h.version ?? ""), method: String(h.method_version ?? ""),
        })}
      </p>
      {typeof h.placeholder_note === "string" && <Note tone="warn">{t("rasikh.reports.previewNote")}</Note>}
      {typeof h.stamp_en === "string" && <Note>{locale === "ar" ? String(h.stamp_ar) : h.stamp_en}</Note>}
    </div>
  );
}

export function FiguresRow({ f }: { f: Figures }) {
  const t = useT();
  // Pupils sat, but nothing they did may be reported: say why, never show a row of dashes.
  if (f.sat > 0 && f.pupils_with_result === 0) return (
    <span className="flex flex-col gap-1 text-sm">
      <span>{t("rasikh.reports.sat", { sat: f.sat, roster: f.roster })}</span>
      <span className="text-muted-foreground">{t("rasikh.reports.nothingCounts")}</span>
    </span>
  );
  return (
    <span className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
      <span>{t("rasikh.reports.sat", { sat: f.sat, roster: f.roster })}</span>
      <span>{t("rasikh.reports.meanShare", { share: pct(f.mean_share), lo: pct(f.range[0]), hi: pct(f.range[1]) })}</span>
      <span>{t("rasikh.reports.belowMinimum", { n: f.below_minimum })}</span>
      {f.small_group && <span className="text-muted-foreground">{t("rasikh.reports.smallGroup")}</span>}
    </span>
  );
}

export function StandardTitle({ s }: { s: { code: string; title_ar?: string; title_en?: string | null; provenance_note?: string | null } }) {
  const locale = useLocale();
  const t = useT();
  if (s.code === "all") return <span>{t("rasikh.reports.allStandards")}</span>;
  return (
    <span>
      <span dir="ltr" className="font-mono text-sm text-muted-foreground">{s.code}</span>{" "}
      {locale === "ar" ? s.title_ar : s.title_en ?? s.title_ar}
      {s.provenance_note && <span className="text-xs text-muted-foreground"> ({t("rasikh.placeholderShort")})</span>}
    </span>
  );
}
