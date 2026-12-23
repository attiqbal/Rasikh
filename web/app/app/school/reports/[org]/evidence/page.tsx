"use client";

// The school evidence pack for leaders (Rasikh 2031 B7): a live readiness tracker against the
// 16 national identity rating criteria, with gaps shown, the school's own 1-4 level for each
// criterion (averaged only once every criterion has one; never a predicted rating), and the
// frozen packs with JSON and CSV downloads. Rasikh prepares; the school reviews and submits.
// Nothing is sent to the ministry.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { SchoolPlan, RegulatoryChecklist } from "@/components/evidence-entries";
import { evidenceApi, type Entries, type PackHeader, type Tracker } from "@/lib/evidence";
import { camel, schoolYearStart } from "@/lib/rasikh";

export default function EvidencePackPage({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b7.pack.title"));
  const [year, setYear] = useState(schoolYearStart());
  const [tracker, setTracker] = useState<Tracker | null>(null);
  const [packs, setPacks] = useState<PackHeader[]>([]);
  const [revisions, setRevisions] = useState<Record<string, number>>({});
  const [entries, setEntries] = useState<Entries | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const fail = useCallback((e: unknown, fallback: string) => {
    setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : e instanceof ApiError ? e.message : fallback);
  }, [t]);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [tr, ps, en] = await Promise.all([evidenceApi.tracker(org, year), evidenceApi.packs(org, year), evidenceApi.entries(org, year)]);
      setTracker(tr);
      setPacks(ps);
      setEntries(en);
      setRevisions(Object.fromEntries(en.entries.filter((e) => e.kind === "criterion_level").map((e) => [e.code, e.revision])));
    } catch (e) {
      fail(e, t("rasikh.loadFailed"));
    }
  }, [org, year, fail, t]);
  useEffect(() => { void load(); }, [load]);

  async function saveLevel(code: string, level: number) {
    setError(null);
    try {
      const r = await evidenceApi.saveLevel(org, code, { school_year: year, level, revision: revisions[code] ?? 0 });
      setRevisions((x) => ({ ...x, [code]: r.revision }));
      setStatus(t("b7.pack.levelSaved", { code }));
      await load();
    } catch (e) {
      fail(e, t("rasikh.saveFailed"));
    }
  }

  async function withdraw(p: PackHeader) {
    if (!window.confirm(t("b7.pack.withdrawSure", { version: p.version }))) return;
    setError(null);
    try { await evidenceApi.withdraw(p.pack_id); setStatus(t("b7.pack.withdrawn", { version: p.version })); await load(); }
    catch (e) { fail(e, t("rasikh.saveFailed")); }
  }

  async function build() {
    setError(null);
    setBusy(true);
    try {
      const p = await evidenceApi.build(org, year);
      setStatus(t("b7.pack.built", { version: p.version }));
      await load();
    } catch (e) {
      fail(e, t("rasikh.saveFailed"));
    } finally {
      setBusy(false);
    }
  }

  const name = (x: { en: string; ar: string }) => (locale === "ar" ? x.ar : x.en);
  const levels = [1, 2, 3, 4];
  const rating = tracker?.school_rating;
  const held = tracker ? tracker.criteria.filter((c) => !c.gap).length : 0;
  return (
    <div className="flex flex-col gap-8">
      <Link href={`/app/school/reports/${org}`} className="w-fit text-sm underline">{t("b7.pack.back")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b7.pack.title")}</h1>
      <p className="max-w-prose text-sm text-muted-foreground">{t("b7.pack.intro")}</p>
      <label className="flex items-center gap-3">
        <span className="text-sm font-medium text-heading">{t("rasikh.reports.schoolYear")}</span>
        <select value={year} onChange={(e) => setYear(Number(e.target.value))} className="min-h-11 rounded-sm border border-border bg-background px-3">
          {[0, 1, 2].map((d) => schoolYearStart() - d).map((y) => <option key={y} value={y}>{`${y}-${y + 1}`}</option>)}
        </select>
      </label>
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>

      {tracker && (
        <section aria-labelledby="b7-tracker" className="flex flex-col gap-3">
          <h2 id="b7-tracker" className="text-2xl font-semibold text-heading">{t("b7.pack.tracker")}</h2>
          <Surface className="flex flex-col gap-2 p-4">
            <p className="text-lg font-semibold">{t("b7.pack.held", { held, total: tracker.criteria_count })}</p>
            {rating?.overall ? (
              <p>{t("b7.pack.ownRating", { average: rating.overall.average.toFixed(2), band: name(rating.overall) })}</p>
            ) : (
              <p className="text-sm text-muted-foreground">{t("b7.pack.needLevels", { n: rating?.criteria_without_level.length ?? 0 })}</p>
            )}
            <p className="text-xs text-muted-foreground">{t("b7.pack.notPrediction")}</p>
          </Surface>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("b7.pack.tableCaption")}</caption>
              <thead>
                <tr className="border-b border-border text-start">
                  <th scope="col" className="p-2 text-start">{t("b7.pack.criterion")}</th>
                  <th scope="col" className="p-2 text-start">{t("b7.pack.evidence")}</th>
                  <th scope="col" className="p-2 text-start">{t("b7.pack.level")}</th>
                </tr>
              </thead>
              <tbody>
                {tracker.criteria.map((c) => (
                  <tr key={c.code} className="border-b border-border align-top">
                    <th scope="row" className="p-2 text-start font-normal"><bdi className="font-mono">{c.code}</bdi> {name(c)}</th>
                    <td className="p-2">
                      {c.gap ? <span className="font-medium">{t("b7.pack.gap")}</span>
                        : <span>{[...c.reports_evidence, ...c.b7_and_connected_evidence].map((k) => t(`b7.sections.${camel(k.replace(".", "_"))}`)).join(" · ")}</span>}
                    </td>
                    <td className="p-2">
                      <label className="sr-only" htmlFor={`lv-${c.code}`}>{t("b7.pack.levelFor", { code: c.code })}</label>
                      <select id={`lv-${c.code}`} value={c.school_level ?? ""} onChange={(e) => e.target.value && saveLevel(c.code, Number(e.target.value))}
                        className="min-h-11 rounded-sm border border-border bg-background px-2">
                        <option value="">{t("b7.pack.noLevel")}</option>
                        {levels.map((l) => <option key={l} value={l}>{t(`b7.levels.l${l}`)}</option>)}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {entries && <SchoolPlan key={`p-${year}`} org={org} year={year} entries={entries} />}
      {entries && <RegulatoryChecklist key={`c-${year}`} org={org} year={year} entries={entries} />}

      <section aria-labelledby="b7-packs" className="flex flex-col gap-3">
        <h2 id="b7-packs" className="text-2xl font-semibold text-heading">{t("b7.pack.packs")}</h2>
        <p className="text-sm text-muted-foreground">{t("b7.pack.submission")}</p>
        <div><Btn onClick={build} disabled={busy}>{busy ? t("common.loading") : t("b7.pack.build")}</Btn></div>
        {packs.length === 0 ? <p className="text-sm">{t("b7.pack.none")}</p> : (
          <ul className="flex flex-col gap-2 text-sm">
            {packs.map((p) => (
              <li key={p.pack_id} className="flex flex-wrap items-center gap-3">
                <span>{t("b7.pack.line", { version: p.version, date: new Date(p.built_at).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB") })}</span>
                {p.status !== "built" && <span className="text-muted-foreground">({t(`b7.pack.status.${p.status}`)})</span>}
                <a className="underline" href={evidenceApi.packJsonUrl(p.pack_id)} download>{t("b7.pack.json")}</a>
                <a className="underline" href={evidenceApi.packCsvUrl(p.pack_id)} download>{t("b7.pack.csv")}</a>
                {p.status === "built" && <button type="button" className="min-h-11 underline" aria-label={t("b7.pack.withdrawOne", { version: p.version })} onClick={() => withdraw(p)}>{t("b7.pack.withdraw")}</button>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
