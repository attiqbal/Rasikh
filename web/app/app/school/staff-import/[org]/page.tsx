"use client";

// Staff from a CSV (Rasikh 2031 B1), for school admins: preview first (nothing changes), then
// apply. Rows with problems are skipped and listed by row number; the file itself is not kept.

import { use, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { camel } from "@/lib/rasikh";
import { b1Code, timetableApi, type StaffImport } from "@/lib/timetable";

const EXAMPLE = "email,role,name,class,subject,periods_per_week\nteacher@school.qa,teacher,Ms Huda,5A,arabic,6\nleader@school.qa,school_leader,Mr Salem,,,";

export default function StaffImportPage({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const [csv, setCsv] = useState("");
  const [result, setResult] = useState<StaffImport | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(t("b1.import.title"));

  async function go(apply: boolean) {
    setError(null);
    try { setResult(await timetableApi.importStaff(org, csv, apply)); }
    catch (e) { const c = b1Code(e); setError(c ? t(`b1.err.${c}`) : t("school.saveFailed")); }
  }
  async function readFile(f: File | undefined) {
    if (f) setCsv(await f.text());
  }

  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/timetable/${org}`} className="w-fit text-sm underline">{t("b1.import.back")}</Link>
      <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{t("b1.import.title")}</h1>
      <Surface className="p-6">
        <p className="mb-2">{t("b1.import.intro")}</p>
        <pre dir="ltr" tabIndex={0} aria-label={t("b1.import.title")} className="mb-4 overflow-x-auto rounded-md border border-border p-3 text-xs">{EXAMPLE}</pre>
        <label className="mb-3 block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.import.file")}</span>
          <input type="file" accept=".csv,text/csv" onChange={(e) => void readFile(e.target.files?.[0])} className="min-h-11 w-full max-w-full" />
        </label>
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.import.paste")}</span>
          <textarea dir="ltr" rows={8} value={csv} onChange={(e) => setCsv(e.target.value)}
            className="w-full rounded-sm border border-border bg-background px-3 py-2 font-mono text-sm" />
        </label>
        <div className="mt-4 flex flex-wrap gap-3">
          <Btn tone="outline" disabled={!csv.trim()} onClick={() => go(false)}>{t("b1.import.preview")}</Btn>
          <Btn disabled={!csv.trim() || !result || result.applied} onClick={() => go(true)}>{t("b1.import.apply")}</Btn>
        </div>
      </Surface>
      <ErrorNote message={error} />
      {result && (
        <Surface className="p-6">
          <p role="status" className="font-semibold text-heading">
            {t(result.applied ? "b1.import.applied" : "b1.import.previewed", { ok: result.rows_ok, total: result.rows_total })}
          </p>
          {result.problems.length > 0 && (
            <ul className="mt-3 list-inside list-disc">
              {result.problems.map((p) => <li key={`${p.row}-${p.code}`}>{t("b1.import.problem", { row: p.row, problem: t(`b1.import.code.${camel(p.code)}`) })}</li>)}
            </ul>
          )}
        </Surface>
      )}
    </div>
  );
}
