"use client";
// Pieces the question and check screens share: the page frame with its three tabs, the standard
// chooser with how many questions each standard has, and refusals in the reader's language.

import Link from "next/link";
import { useMemo, useState, type ReactNode } from "react";
import { ErrorNote, Field } from "@/components/ui";
import { PageHead, Select } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { placePath, questionsApi, type Counted, type Place, type Tag, type Use } from "@/lib/questions";
import { LOOP_SUBJECTS } from "@/lib/subjects";
import { useLoad } from "@/lib/use-load";

const KNOWN = new Set([
  "question_text", "options", "same_options", "one_right", "number", "too_long", "standard", "one_subject", "unknown_standard",
  "not_yours", "fixed_use", "own_question", "say_why", "file", "columns", "too_many", "level", "language", "use",
  "leaders_only", "repeat_of", "check_size", "too_few", "no_questions",
]);

/** What went wrong, in the reader's language where the server gave a reason we know. */
export function useSay() {
  const t = useT();
  return (e: unknown): string => {
    if (!(e instanceof ApiError)) return t("screens.saveFailed");
    if (e.code && KNOWN.has(e.code)) return t(`questions.err.${camel(e.code)}`);
    return e.message;
  };
}

export function PlaceFrame({ place, title, intro, tab, children }: {
  place: Place; title: string; intro?: string; tab: "list" | "import" | "checks" | null; children: ReactNode;
}) {
  const t = useT();
  const base = placePath(place);
  const tabs = [["list", base], ["import", `${base}/import`], ["checks", `${base}/checks`]] as const;
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={title} intro={intro} back={tab ? { href: "/app/school", label: t("school.backToSchool") } : { href: base, label: t("questions.back") }} />
      {tab && (
        <nav aria-label={t("questions.title")} className="flex flex-wrap gap-x-6 border-b border-border">
          {tabs.map(([key, href]) => (
            <Link key={key} href={href} aria-current={tab === key ? "page" : undefined}
              className={`inline-flex min-h-11 items-center border-b-2 ${tab === key ? "border-primary font-semibold text-heading" : "border-transparent"}`}>
              {t(`questions.tab.${key}`)}
            </Link>
          ))}
        </nav>
      )}
      {children}
    </div>
  );
}

export function SubjectGrade({ subject, grade, onSubject, onGrade, any }: {
  subject: string; grade: string; onSubject: (v: string) => void; onGrade: (v: string) => void; any?: boolean;
}) {
  const t = useT();
  return (
    <>
      <Select label={t("questions.subject")} value={subject} onChange={(e) => onSubject(e.target.value)}>
        {any && <option value="">{t("questions.anySubject")}</option>}
        {LOOP_SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${s}`)}</option>)}
      </Select>
      <Select label={t("school.grade")} value={grade} onChange={(e) => onGrade(e.target.value)}>
        {any && <option value="">{t("questions.anyGrade")}</option>}
        {Array.from({ length: 13 }, (_, g) => <option key={g} value={g}>{g === 0 ? t("school.kg") : g}</option>)}
      </Select>
    </>
  );
}

export function StandardText({ s }: { s: { code: string; text_ar: string | null; text_en: string | null } }) {
  const locale = useLocale();
  const ar = locale === "ar" ? !!s.text_ar : !s.text_en;
  return (
    <span className="min-w-0">
      <span className="me-2 font-mono text-sm text-muted-foreground"><bdi dir="ltr">{s.code}</bdi></span>
      <span lang={ar ? "ar" : "en"} dir="auto">{ar ? s.text_ar : s.text_en}</span>
    </span>
  );
}

/** Tick standards of one subject and grade. `use` shows how many questions each one has. */
export function StandardChooser({ load, chosen, onChange, max, use, need = 0, empty, deps }: {
  load: () => Promise<Counted[]>; deps: unknown[]; chosen: string[]; onChange: (ids: string[], rows: Counted[]) => void;
  max: number; use?: Use; need?: number; empty?: string;
}) {
  const t = useT();
  const { data, error } = useLoad(load, deps);
  const [find, setFind] = useState("");
  const shown = useMemo(() => {
    const q = find.trim().toLocaleLowerCase();
    return (data ?? []).filter((s) => !q || `${s.code} ${s.text_ar} ${s.text_en ?? ""}`.toLocaleLowerCase().includes(q));
  }, [data, find]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  if (data.length === 0) return <p className="text-muted-foreground">{t("questions.noStandards")}</p>;
  if (empty && use && data.every((s) => s[use] === 0)) return <p>{empty}</p>;
  return (
    <fieldset className="flex min-w-0 flex-col gap-3">
      <legend className="mb-1.5 text-sm font-medium text-heading">{t("questions.standards", { n: chosen.length, max })}</legend>
      {data.length > 8 && <Field label={t("questions.findStandard")} type="search" value={find} onChange={(e) => setFind(e.target.value)} />}
      <ul className="max-h-80 overflow-y-auto rounded-md border border-border px-4" tabIndex={0} aria-label={t("questions.standardList")}>
        {shown.map((s) => {
          const on = chosen.includes(s.id);
          const have = use ? s[use] : null;
          const off = !on && (chosen.length >= max || (have !== null && need > 0 && have < need));
          return (
            <li key={s.id} className="border-b border-border last:border-0">
              <label className={`flex min-h-11 items-start gap-3 py-2 ${off ? "text-muted-foreground" : ""}`}>
                <input type="checkbox" checked={on} disabled={off} className="mt-1 size-5 shrink-0 accent-[var(--primary)]"
                  onChange={(e) => onChange(e.target.checked ? [...chosen, s.id] : chosen.filter((x) => x !== s.id), data)} />
                <span className="flex min-w-0 flex-1 flex-col gap-1">
                  <StandardText s={s} />
                  {have !== null && <span className="text-sm text-muted-foreground">{have === 0 ? t("questions.none") : t(use === "check" ? "questions.haveCheck" : "questions.havePractice", { n: have })}</span>}
                </span>
              </label>
            </li>
          );
        })}
        {shown.length === 0 && <li className="py-3 text-muted-foreground">{t("questions.noMatch")}</li>}
      </ul>
    </fieldset>
  );
}

export const placeLoader = (place: Place, subject: string, grade: string) => () => questionsApi.standards(place, subject, Number(grade));

export function Tags({ tags }: { tags: Tag[] }) {
  return <ul className="flex flex-col gap-1 text-sm">{tags.map((s) => <li key={s.id}><StandardText s={s} /></li>)}</ul>;
}
