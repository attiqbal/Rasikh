"use client";

// Who sat a period's checks (Rasikh WS5), so a leader can leave a sitting out of the report when
// something went wrong on the day. No scores show here: the reason is what happened, not the mark.
// Every exclusion is counted, with its reason, in the report.

import { useCallback, useEffect, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { camel, reportsApi, type ExclusionReason, type PeriodSitting } from "@/lib/rasikh";

const REASONS: ExclusionReason[] = ["absent_or_ill", "accommodation_not_given", "technical_problem", "new_arrival", "other"];

export function PeriodSittings({ org, year, subject }: { org: string; year: number; subject: string }) {
  const t = useT();
  const locale = useLocale();
  const [seq, setSeq] = useState(0);
  const [rows, setRows] = useState<PeriodSitting[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    if (!seq) return;
    try { setRows((await reportsApi.periodSittings(org, seq, year, subject)).sittings); setError(null); }
    catch (e) { setRows(null); setError(e instanceof ApiError && e.status === 404 ? t("rasikh.sittings.noPeriod") : t("rasikh.loadFailed")); }
  }, [org, seq, year, subject, t]);
  useEffect(() => { setRows(null); void load(); }, [load]);

  async function change(action: () => Promise<unknown>) {
    setError(null);
    try { await action(); await load(); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  return (
    <section aria-labelledby="sittings" className="flex flex-col gap-3">
      <h2 id="sittings" className="text-2xl font-semibold text-heading">{t("rasikh.sittings.title")}</h2>
      <Card>
        <p className="mb-3 text-sm text-muted-foreground">{t("rasikh.sittings.intro")}</p>
        <label className="flex w-fit flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-heading">{t("rasikh.sittings.period")}</span>
          <select value={seq} onChange={(e) => setSeq(Number(e.target.value))} className="min-h-11 rounded-sm border border-border bg-background px-3">
            <option value={0}>{t("rasikh.sittings.choose")}</option>
            {[1, 2, 3].map((n) => <option key={n} value={n}>{t("rasikh.sittings.periodN", { n })}</option>)}
          </select>
        </label>
        <div className="mt-3 flex flex-col gap-3">
          <ErrorNote message={error} />
          {rows && rows.length === 0 && <p className="text-muted-foreground">{t("rasikh.sittings.none")}</p>}
          {rows && rows.length > 0 && (
            <ul className="flex flex-col gap-2">
              {rows.map((r) => (
                <li key={r.sitting_id} className="flex flex-wrap items-center justify-between gap-2 border-t border-hairline pt-2 first:border-t-0">
                  <span><span className="font-semibold text-heading">{r.name || "?"}</span> <span className="text-sm text-muted-foreground"><bdi>{r.class}</bdi> · {day(r.started_at, locale)}</span></span>
                  {r.exclusion ? (
                    <span className="flex flex-wrap items-center gap-2 text-sm">
                      {t("rasikh.sittings.leftOut", { reason: t(`rasikh.sittings.reason.${camel(r.exclusion.reason)}`) })}
                      <button type="button" className="min-h-11 underline" onClick={() => change(() => reportsApi.putBack(r.exclusion!.id))}>{t("rasikh.sittings.putBack")}</button>
                    </span>
                  ) : (
                    <select value="" aria-label={t("rasikh.sittings.leaveOutFor", { name: r.name })} onChange={(e) => { const why = e.target.value as ExclusionReason; void change(() => reportsApi.exclude(r.sitting_id, why)); }}
                      className="min-h-11 rounded-sm border border-border bg-background px-3 text-sm">
                      <option value="" disabled>{t("rasikh.sittings.leaveOut")}</option>
                      {REASONS.map((x) => <option key={x} value={x}>{t(`rasikh.sittings.reason.${camel(x)}`)}</option>)}
                    </select>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </Card>
    </section>
  );
}
