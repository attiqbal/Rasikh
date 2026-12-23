"use client";
// The sections of an individual plan, to read and to write. The server sends the format (which
// sections, in what order, with both languages' labels), so the ministry's own form can replace
// the placeholder without a change here.

import { Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { TextArea } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { day } from "@/components/rasikh";
import type { FormatSection, Goal, Provision, Sections, SectionValue } from "@/lib/support";

const MAX = 12;
export const useLabel = () => {
  const locale = useLocale();
  return (s: FormatSection) => (locale === "ar" ? s.label_ar : s.label_en);
};

export function PlanRead({ format, sections, heading = "h2" }: { format: FormatSection[]; sections: Sections; heading?: "h2" | "h4" }) {
  const t = useT();
  const locale = useLocale();
  const label = useLabel();
  const H = heading;
  return (
    <div className="flex flex-col gap-5">
      {format.filter((s) => sections[s.key]).map((s) => {
        const v = sections[s.key]!;
        return (
          <section key={s.key}>
            <H className="mb-1 font-semibold text-heading">{label(s)}</H>
            {s.kind === "text" && <p dir="auto" className="whitespace-pre-wrap">{v as string}</p>}
            {s.kind === "list" && <ul className="list-disc ps-5">{(v as string[]).map((x, i) => <li key={i} dir="auto">{x}</li>)}</ul>}
            {s.kind === "goals" && (
              <ul className="flex flex-col gap-2">
                {(v as Goal[]).map((g, i) => (
                  <li key={i}>
                    <p dir="auto">{g.goal}</p>
                    <p className="text-sm text-muted-foreground">
                      {t("plans.measuredBy")} <bdi>{g.measure}</bdi>
                      {g.standard_code && <> · <bdi dir="ltr" className="font-mono">{g.standard_code}</bdi></>}
                      {g.review_on && <> · {t("plans.reviewOn", { date: day(g.review_on, locale) })}</>}
                    </p>
                  </li>
                ))}
              </ul>
            )}
            {s.kind === "provision" && (
              <ul className="flex flex-col gap-1">
                {(v as Provision[]).map((p, i) => <li key={i}><bdi>{p.what}</bdi> · <bdi>{p.who}</bdi> · <bdi>{p.how_often}</bdi></li>)}
              </ul>
            )}
          </section>
        );
      })}
    </div>
  );
}

/** What the form holds, tidied for the server: empty rows and empty sections are dropped. */
export function tidy(format: FormatSection[], sections: Sections): Sections {
  const out: Sections = {};
  for (const s of format) {
    const v = sections[s.key];
    if (!v) continue;
    if (s.kind === "text") { if ((v as string).trim()) out[s.key] = (v as string).trim(); continue; }
    const rows = (v as (string | Goal | Provision)[]).filter((r) => typeof r === "string" ? r.trim() : Object.values(r).some((x) => x?.trim()));
    if (rows.length > 0) {
      out[s.key] = rows.map((r) => typeof r === "string" ? r.trim() : Object.fromEntries(Object.entries(r).map(([k, x]) => [k, x?.trim() || null]))) as SectionValue;
    }
  }
  return out;
}

/** A row someone began but did not finish: the server would refuse it. */
export function unfinished(format: FormatSection[], sections: Sections): boolean {
  return format.some((s) => {
    const rows = sections[s.key];
    if (!Array.isArray(rows)) return false;
    return rows.some((r) => {
      if (typeof r === "string") return false;
      const need = s.kind === "goals" ? [(r as Goal).goal, (r as Goal).measure] : [(r as Provision).what, (r as Provision).who, (r as Provision).how_often];
      return Object.values(r).some((x) => x?.trim()) && need.some((x) => !x?.trim());
    });
  });
}

export function PlanWrite({ format, value, onChange }: { format: FormatSection[]; value: Sections; onChange: (s: Sections) => void }) {
  const t = useT();
  const label = useLabel();
  const set = (key: string, v: SectionValue) => onChange({ ...value, [key]: v });
  return (
    <div className="flex flex-col gap-6">
      {format.map((s) => {
        const name = s.required ? label(s) : t("plans.optional", { label: label(s) });
        if (s.kind === "text") {
          return <TextArea key={s.key} label={name} required={s.required} maxLength={2000} value={(value[s.key] as string) ?? ""} onChange={(e) => set(s.key, e.target.value)} />;
        }
        const blank = s.kind === "list" ? "" : s.kind === "goals" ? { goal: "", measure: "" } : { what: "", who: "", how_often: "" };
        const rows = ((value[s.key] as (string | Goal | Provision)[] | undefined)?.length ? value[s.key] : [blank]) as (string | Goal | Provision)[];
        const put = (i: number, r: string | Goal | Provision) => set(s.key, rows.map((x, j) => (j === i ? r : x)) as SectionValue);
        return (
          <fieldset key={s.key} className="flex min-w-0 flex-col gap-3">
            <legend className="mb-2 font-semibold text-heading">{name}</legend>
            {rows.map((r, i) => (
              <div key={i} className="flex min-w-0 flex-col gap-3 border-b border-border pb-4">
                {typeof r === "string" ? (
                  <Field label={t("plans.numbered", { label: label(s), n: i + 1 })} maxLength={2000} value={r} onChange={(e) => put(i, e.target.value)} />
                ) : s.kind === "goals" ? (
                  <>
                    <TextArea label={t("plans.goal", { n: i + 1 })} rows={2} maxLength={2000} value={(r as Goal).goal} onChange={(e) => put(i, { ...(r as Goal), goal: e.target.value })} />
                    <Field label={t("plans.measure")} maxLength={2000} value={(r as Goal).measure} onChange={(e) => put(i, { ...(r as Goal), measure: e.target.value })} />
                    <div className="grid gap-3 sm:grid-cols-2">
                      <Field label={t("plans.standard")} dir="ltr" maxLength={40} value={(r as Goal).standard_code ?? ""} onChange={(e) => put(i, { ...(r as Goal), standard_code: e.target.value })} />
                      <Field label={t("plans.goalReview")} type="date" value={(r as Goal).review_on ?? ""} onChange={(e) => put(i, { ...(r as Goal), review_on: e.target.value })} />
                    </div>
                  </>
                ) : (
                  <div className="grid gap-3 sm:grid-cols-3">
                    <Field label={t("plans.what")} maxLength={2000} value={(r as Provision).what} onChange={(e) => put(i, { ...(r as Provision), what: e.target.value })} />
                    <Field label={t("plans.who")} maxLength={2000} value={(r as Provision).who} onChange={(e) => put(i, { ...(r as Provision), who: e.target.value })} />
                    <Field label={t("plans.howOften")} maxLength={2000} value={(r as Provision).how_often} onChange={(e) => put(i, { ...(r as Provision), how_often: e.target.value })} />
                  </div>
                )}
                {rows.length > 1 && <span><Btn tone="quiet" onClick={() => set(s.key, rows.filter((_, j) => j !== i) as SectionValue)}>{t("plans.remove", { n: i + 1 })}</Btn></span>}
              </div>
            ))}
            {rows.length < MAX && <span><Btn tone="outline" onClick={() => set(s.key, [...rows, blank] as SectionValue)}>{t("plans.addRow")}</Btn></span>}
          </fieldset>
        );
      })}
    </div>
  );
}
