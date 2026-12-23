"use client";

// Small shared pieces for Rasikh's learning screens: a standard's code and text, a study band,
// and the notes every screen must carry (study aid, placeholder data, locally configured).

import type { ReactNode } from "react";
import { useLocale, useT } from "@/components/i18n-provider";
import { standardText, type Labels } from "@/lib/rasikh";

export function StandardName({ labels, id }: { labels: Labels; id: string }) {
  const locale = useLocale();
  const t = useT();
  const s = standardText(labels, id, locale);
  if (!s.code) return <span className="text-muted-foreground">{t("rasikh.unknownStandard")}</span>;
  return (
    <span>
      <span dir="ltr" className="font-mono text-sm text-muted-foreground">{s.code}</span>{" "}
      <span dir="auto">{s.text}</span>
    </span>
  );
}

/** A band: 1 is the most secure. Never a score, a rank or a comparison with other pupils. */
export function Band({ band, range }: { band: number | null; range?: [number, number] }) {
  const t = useT();
  if (band === null) return <span className="text-muted-foreground">{t("rasikh.noBandYet")}</span>;
  return (
    <span className="inline-flex items-center gap-2">
      <span className="rounded-full border border-border px-2 py-0.5 text-sm font-semibold text-heading">
        {t("rasikh.band", { n: band })}
      </span>
      {range && range[0] !== range[1] && (
        <span className="text-xs text-muted-foreground">{t("rasikh.bandRange", { best: range[0], worst: range[1] })}</span>
      )}
    </span>
  );
}

export function Note({ children, tone = "muted" }: { children: ReactNode; tone?: "muted" | "warn" }) {
  const cls = tone === "warn" ? "border-2 border-primary text-heading" : "border border-border text-muted-foreground";
  return <p className={`rounded-sm p-3 text-sm ${cls}`}>{children}</p>;
}

/** The notes a study-aid view carries: it is not reported evidence, and placeholder data is named. */
export function StudyAidNotes({ placeholder, local }: { placeholder: string | null; local: string[] }) {
  const t = useT();
  return (
    <div className="flex flex-col gap-2">
      <Note>{t("rasikh.studyAidNote")}</Note>
      {placeholder && <Note tone="warn">{t("rasikh.placeholderNote")}</Note>}
      {local.length > 0 && <Note>{t("rasikh.locallyConfigured")}</Note>}
    </div>
  );
}

export function when(iso: string, locale: string): string {
  return new Date(iso).toLocaleString(locale === "ar" ? "ar-QA" : "en-GB", { dateStyle: "medium", timeStyle: "short" });
}

export function day(iso: string, locale: string): string {
  return new Date(iso).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB", { dateStyle: "medium" });
}
