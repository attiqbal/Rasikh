"use client";

// The school's own words beside the evidence pack (Rasikh B7): its educational plan, section by
// section, and a self-review against the themes of the ministry's guide for private schools.
// School leaders write here; Rasikh sends nothing to the ministry and gives no result.

import { useState, type FormEvent } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select, TextArea } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { CHECKLIST_STATUSES, evidenceApi, type ChecklistStatus, type Entries, type Entry, type EntryKind } from "@/lib/evidence";
import { camel } from "@/lib/rasikh";

type Props = { org: string; year: number; entries: Entries };

function useEntry(org: string, year: number, kind: EntryKind, code: string, all: Entry[]) {
  const t = useT();
  const [entry, setEntry] = useState<Entry | null>(all.find((e) => e.kind === kind && e.code === code) ?? null);
  const [error, setError] = useState<string | null>(null);
  async function save(body: { status?: ChecklistStatus; text?: string | null }) {
    setError(null);
    try { setEntry(await evidenceApi.saveEntry(org, kind, code, { school_year: year, revision: entry?.revision ?? 0, ...body })); return true; }
    catch (e) { setError(e instanceof ApiError && e.status !== 404 ? e.message : t(e instanceof ApiError ? "evidenceEntries.leadersOnly" : "screens.saveFailed")); return false; }
  }
  return { entry, error, save };
}

export function SchoolPlan({ org, year, entries }: Props) {
  const t = useT();
  return (
    <section aria-labelledby="b7-plan" className="flex flex-col gap-3">
      <h2 id="b7-plan" className="text-2xl font-semibold text-heading">{t("evidenceEntries.plan")}</h2>
      <Note>{t("evidenceEntries.planIntro")}</Note>
      <Surface className="divide-y divide-border px-5">
        {entries.plan_sections.map((s) => <PlanSection key={s.code} org={org} year={year} s={s} all={entries.entries} />)}
      </Surface>
    </section>
  );
}

function PlanSection({ org, year, s, all }: { org: string; year: number; s: Entries["plan_sections"][number]; all: Entry[] }) {
  const t = useT();
  const locale = useLocale();
  const { entry, error, save } = useEntry(org, year, "plan_section", s.code, all);
  const [text, setText] = useState(entry?.text ?? "");
  const [saved, setSaved] = useState(false);
  const title = locale === "ar" ? s.ar : s.en;
  return (
    <details className="py-2">
      <summary className="min-h-11 cursor-pointer py-2 font-medium text-heading">
        <bdi>{s.code}</bdi>. {title} <span className="text-sm font-normal text-muted-foreground">{t(entry?.text ? "evidenceEntries.written" : s.drafted ? "evidenceEntries.drafted" : "evidenceEntries.empty")}</span>
      </summary>
      <form className="flex flex-col gap-3 pb-3" onSubmit={async (e: FormEvent) => { e.preventDefault(); setSaved(await save({ text: text.trim() || null })); }}>
        <TextArea label={t("evidenceEntries.schoolWords")} rows={6} maxLength={4000} value={text} onChange={(e) => { setText(e.target.value); setSaved(false); }}
          hint={s.drafted ? t("evidenceEntries.draftedHint") : undefined} />
        <ErrorNote message={error} />
        <div className="flex items-center gap-3"><Btn type="submit">{t("evidenceEntries.save")}</Btn>{saved && <span role="status">{t("evidenceEntries.saved")}</span>}</div>
      </form>
    </details>
  );
}

export function RegulatoryChecklist({ org, year, entries }: Props) {
  const t = useT();
  const locale = useLocale();
  return (
    <section aria-labelledby="b7-check" className="flex flex-col gap-3">
      <h2 id="b7-check" className="text-2xl font-semibold text-heading">{t("evidenceEntries.checklist")}</h2>
      <Note>{t("evidenceEntries.checklistIntro")}</Note>
      {entries.checklist.map((a) => (
        <Surface key={a.code} className="p-5">
          <h3 className="mb-2 font-semibold text-heading">{locale === "ar" ? a.ar : a.en}</h3>
          <ul className="flex flex-col divide-y divide-border">{a.items.map((i) => <Item key={i.code} org={org} year={year} item={i} all={entries.entries} />)}</ul>
        </Surface>
      ))}
    </section>
  );
}

function Item({ org, year, item, all }: { org: string; year: number; item: { code: string; en: string; ar: string }; all: Entry[] }) {
  const t = useT();
  const locale = useLocale();
  const { entry, error, save } = useEntry(org, year, "checklist", item.code, all);
  const [text, setText] = useState(entry?.text ?? "");
  const [saved, setSaved] = useState(false);
  const status = entry?.status ?? "";
  return (
    <li className="flex flex-col gap-2 py-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <span className="min-w-60 flex-1">{locale === "ar" ? item.ar : item.en}</span>
        <div className="w-48">
          <Select label={t("evidenceEntries.status")} aria-label={`${t("evidenceEntries.status")}: ${locale === "ar" ? item.ar : item.en}`} value={status}
            onChange={async (e) => { if (e.target.value) setSaved(await save({ status: e.target.value as ChecklistStatus, text: text.trim() || null })); }}>
            {!status && <option value="">{t("evidenceEntries.notAnswered")}</option>}
            {CHECKLIST_STATUSES.map((s) => <option key={s} value={s}>{t(`evidenceEntries.is.${camel(s)}`)}</option>)}
          </Select>
        </div>
      </div>
      {status && (
        <details>
          <summary className="min-h-11 cursor-pointer py-2 text-sm underline">{t(entry?.text ? "evidenceEntries.seeNote" : "evidenceEntries.addNote")}</summary>
          <TextArea label={t("evidenceEntries.note")} maxLength={4000} value={text} onChange={(e) => { setText(e.target.value); setSaved(false); }} />
          <Btn tone="outline" className="mt-2" onClick={async () => setSaved(await save({ status: status as ChecklistStatus, text: text.trim() || null }))}>{t("evidenceEntries.save")}</Btn>
        </details>
      )}
      <ErrorNote message={error} />
      {saved && <span role="status" className="text-sm">{t("evidenceEntries.saved")}</span>}
    </li>
  );
}
