"use client";

// National and regional view (Rasikh WS10), shared by the synthetic demo and an authority's own
// figures. It ranks gaps, never schools; a region's schools are listed by name, never ranked.

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { SubjectPicker, useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import type { NationalCalls } from "@/lib/national-api";
import { camel } from "@/lib/rasikh";
import {
  clamp01, labelOf, pct, points, range,
  type Direction, type Figure, type Gap, type Lever, type Overview, type RegionView, type ReleaseHeader,
} from "@/lib/national";

type Locale = "en" | "ar";

/** The national and regional view. The demo page passes the synthetic data's calls; an authority's
 * page passes the real ones and, for a nation, the panel that makes a new set of figures. */
export function NationalView({ calls, title, empty, heading, children }: {
  calls: NationalCalls; title: string; empty: string; heading?: ReactNode; children?: (reload: () => Promise<void>) => ReactNode;
}) {
  const t = useT();
  const locale = useLocale() as Locale;
  useTabTitle(title);
  const [releases, setReleases] = useState<ReleaseHeader[] | null>(null);
  const [releaseId, setReleaseId] = useState<string | null>(null);
  const [grade, setGrade] = useState(0);
  const [view, setView] = useState<Overview | null>(null);
  const [region, setRegion] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadReleases = useCallback(async () => {
    try {
      const r = await calls.releases();
      setReleases(r.releases);
      if (r.releases.length) setReleaseId(r.releases[r.releases.length - 1].id);
    } catch (e) { setError(e instanceof ApiError ? e.message : t("national.loadFailed")); }
  }, [calls, t]);
  useEffect(() => { void loadReleases(); }, [loadReleases]);

  const load = useCallback(async () => {
    if (!releaseId) return;
    try {
      setView(await calls.overview(releaseId, grade));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("national.loadFailed"));
    }
  }, [calls, releaseId, grade, t]);
  useEffect(() => { void load(); }, [load]);

  const subject = releases?.find((r) => r.id === releaseId)?.subject ?? "arabic";
  const taught = [...new Set((releases ?? []).map((r) => r.subject))];
  const inSubject = (releases ?? []).filter((r) => r.subject === subject);
  function chooseSubject(s: string) {
    const last = (releases ?? []).filter((r) => r.subject === s).at(-1);
    if (last) { setReleaseId(last.id); setRegion(null); }
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em] md:text-5xl">{title}</h1>
        {heading}
      </div>
      <ErrorNote message={error} />
      {releases && releases.length === 0 && <p className="text-muted-foreground">{empty}</p>}
      {view && <Banner release={view.release} locale={locale} />}
      {releases && releases.length > 0 && (
        <div className="flex flex-wrap items-end gap-4">
          {taught.length > 1 && <SubjectPicker value={subject} only={taught} onChange={chooseSubject} />}
          <label className="flex flex-col gap-1 text-sm">
            <span className="text-muted-foreground">{t("national.period")}</span>
            <select value={releaseId ?? ""} onChange={(e) => { setReleaseId(e.target.value); setRegion(null); }}
              className="min-h-11 rounded-sm border border-border bg-card px-3 text-heading">
              {inSubject.map((r) => <option key={r.id} value={r.id}>{r.period[locale]}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span className="text-muted-foreground">{t("national.grade")}</span>
            <select value={grade} onChange={(e) => setGrade(Number(e.target.value))}
              className="min-h-11 rounded-sm border border-border bg-card px-3 text-heading">
              <option value={0}>{t("national.allGrades")}</option>
              {(view?.grades ?? []).map((g) => <option key={g} value={g}>{t("national.gradeN", { n: g })}</option>)}
            </select>
          </label>
        </div>
      )}
      {!view && !error && releases && releases.length > 0 && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {view && region && releaseId && (
        <RegionPanel calls={calls} releaseId={releaseId} regionId={region} grade={grade} onClose={() => setRegion(null)} />
      )}
      {view && !region && <NationPanel view={view} grade={grade} onRegion={setRegion} />}
      {children?.(loadReleases)}
    </>
  );
}

function Banner({ release, locale }: { release: ReleaseHeader; locale: Locale }) {
  if (!release.banner) return null;
  return (
    <p role="note" className="rounded-md border-2 border-warning px-4 py-3 font-semibold text-warning">
      {release.banner[locale]}
    </p>
  );
}

function NationPanel({ view, grade, onRegion }: { view: Overview; grade: number; onRegion: (id: string) => void }) {
  const t = useT();
  const locale = useLocale() as Locale;
  const subjectName = useSubjectName();
  const head = view.headline.find((f) => (f.grade ?? 0) === grade) ?? null;
  const threshold = Number(view.release.settings["national.weak_standard_reaching_pct"] ?? 40) / 100;
  return (
    <>
      <Card>
        <h2 className="mb-4 text-xl font-semibold text-heading">{t("national.headline", { subject: subjectName(view.release.subject) })}</h2>
        {head && !head.hidden ? <Headline f={head} /> : <p className="text-muted-foreground">{t("national.hiddenFigure")}</p>}
        <Trend trend={view.trend} />
      </Card>

      <Card>
        <h2 className="text-xl font-semibold text-heading">{t("national.gapsTitle")}</h2>
        <p className="mb-4 text-sm text-muted-foreground">{t("national.gapsIntro")}</p>
        {view.gaps.length === 0 ? <p className="text-muted-foreground">{t("national.noGaps")}</p> : (
          <ol className="flex flex-col gap-4">
            {view.gaps.slice(0, 12).map((g) => <GapItem key={g.id} gap={g} levers={view.levers} regions={view.labels.regions} />)}
          </ol>
        )}
        {view.gaps.length > 12 && <p className="mt-3 text-sm text-muted-foreground">{t("national.moreGaps", { n: view.gaps.length - 12 })}</p>}
      </Card>

      <Card>
        <h2 className="mb-1 text-xl font-semibold text-heading">{t("national.regions")}</h2>
        <p className="mb-3 text-sm text-muted-foreground">{t("national.regionsIntro")}</p>
        <FigureTable rows={view.breakdowns.region} name={(f) => labelOf(f, locale)} onOpen={(f) => f.value && onRegion(f.value)} />
      </Card>

      <div className="grid gap-6 *:min-w-0 md:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-xl font-semibold text-heading">{t("national.curricula")}</h2>
          <FigureTable rows={view.breakdowns.curriculum} name={(f) => t(`national.curriculum.${f.value}`)} />
        </Card>
        <Card>
          <h2 className="mb-3 text-xl font-semibold text-heading">{t("national.voucherTitle")}</h2>
          <FigureTable rows={view.breakdowns.voucher} name={(f) => t(f.value === "true" ? "national.voucherYes" : "national.voucherNo")} />
          {view.tracks.length > 0 && <h2 className="mb-3 mt-6 text-xl font-semibold text-heading">{t("national.tracks")}</h2>}
          {view.tracks.length > 0 && <FigureTable rows={view.tracks} name={(f) => grade ? t(`national.track.${f.track}`) : t("national.trackInGrade", { track: t(`national.track.${f.track}`), n: f.grade ?? "" })} />}
        </Card>
      </div>

      <Card>
        <h2 className="mb-1 text-xl font-semibold text-heading">{t("national.standards")}</h2>
        <p className="mb-3 text-sm text-muted-foreground">{t("national.standardsIntro", { n: Math.round(threshold * 100) })}</p>
        {view.standards.length === 0 ? <p className="text-muted-foreground">{t("national.noRows")}</p> : <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("national.standards")}>
          <table className="w-full text-sm">
            <thead className="text-start text-muted-foreground">
              <tr><th className="py-2 text-start">{t("national.standard")}</th><th className="text-start">{t("national.reaching")}</th><th className="text-end">{t("national.pupils")}</th></tr>
            </thead>
            <tbody>
              {view.standards.map((s) => (
                <tr key={`${s.grade}-${s.standard_id}`} className="border-t border-hairline align-top">
                  <td className="py-2 pe-3">
                    <span className="font-mono text-xs text-muted-foreground" dir="ltr">{s.standard?.code}</span>
                    <span lang="ar" dir="rtl" className="line-clamp-2 block" title={s.standard?.title_ar}>{s.standard?.title_ar}</span>
                    {locale === "en" && s.standard?.title_en && <span className="block text-muted-foreground">{s.standard.title_en}</span>}
                  </td>
                  <td className="min-w-48 py-2"><RangeCell f={s} threshold={threshold} /></td>
                  <td className="py-2 text-end tabular-nums">{s.hidden ? "–" : s.pupils}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>}
      </Card>

      <Method release={view.release} />
    </>
  );
}

function Headline({ f }: { f: Figure }) {
  const t = useT();
  return (
    <dl className="mb-4 grid grid-cols-2 gap-4 md:grid-cols-5">
      <Stat label={t("national.reaching")} value={pct(f.reaching)} sub={range(f.reaching_lower, f.reaching_upper)} />
      <Stat label={t("national.meanScore")} value={pct(f.mean)} sub={range(f.lower, f.upper)} />
      <Stat label={t("national.pupils")} value={String(f.pupils ?? "–")} />
      <Stat label={t("national.schools")} value={String(f.schools ?? "–")} />
      <Stat label={t("national.participation")} value={pct(f.participation)} sub={f.low_participation ? t("national.lowParticipation") : ""} />
    </dl>
  );
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div>
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="text-3xl font-semibold tabular-nums text-heading">{value}</dd>
      {sub && <dd className="text-xs text-muted-foreground tabular-nums">{sub}</dd>}
    </div>
  );
}

function Trend({ trend }: { trend: Overview["trend"] }) {
  const t = useT();
  const locale = useLocale() as Locale;
  return (
    <div>
      <h3 className="mb-2 font-semibold text-heading">{t("national.trend")}</h3>
      <ul className="flex flex-col gap-1 text-sm">
        {trend.map((p) => (
          <li key={p.release_id} className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span className="min-w-56">{p.period[locale]}</span>
            <span className="tabular-nums">{t("national.meanScoreIs", { v: pct(p.figure?.mean) })}</span>
            {p.change && <span className="tabular-nums text-muted-foreground">{t("national.changePts", { v: points(p.change.change) })}</span>}
            <DirectionTag d={p.direction ?? null} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function DirectionTag({ d }: { d: Direction }) {
  const t = useT();
  if (!d) return null;
  const cls = d === "rising" ? "border-success text-success" : d === "falling" ? "border-danger text-danger" : "border-border text-muted-foreground";
  const icon = d === "rising" ? "↑" : d === "falling" ? "↓" : "→";
  return <span className={`rounded-full border px-2 text-xs ${cls}`}><span aria-hidden="true">{icon} </span>{t(`national.direction.${d}`)}</span>;
}

/** One share with its 95% range on a 0-100% track; an optional threshold tick. */
function RangeBar({ value, lo, hi, threshold, label }: { value: number | null; lo: number | null; hi: number | null; threshold?: number; label: string }) {
  if (value === null) return null;
  return (
    <div className="relative h-3 w-full rounded-full bg-muted" role="img" aria-label={label} title={label}>
      {lo !== null && hi !== null && (
        <div className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-border" style={{ insetInlineStart: `${clamp01(lo) * 100}%`, width: `${(clamp01(hi) - clamp01(lo)) * 100}%` }} />
      )}
      <div className="absolute top-0 h-3 w-3 -translate-x-1/2 rounded-full bg-primary rtl:translate-x-1/2" style={{ insetInlineStart: `${clamp01(value) * 100}%` }} />
      {threshold !== undefined && (
        <div className="absolute -top-1 h-5 w-0.5 bg-accent" style={{ insetInlineStart: `${clamp01(threshold) * 100}%` }} />
      )}
    </div>
  );
}

function RangeCell({ f, threshold }: { f: Figure; threshold?: number }) {
  const t = useT();
  if (f.hidden) return <HiddenNote reason={f.hidden} />;
  const label = t("national.reachingRange", { v: pct(f.reaching), r: range(f.reaching_lower, f.reaching_upper) || "–" });
  return (
    <div className="flex items-center gap-3">
      <span className="w-12 tabular-nums text-heading">{pct(f.reaching)}</span>
      <div className="flex-1"><RangeBar value={f.reaching} lo={f.reaching_lower} hi={f.reaching_upper} threshold={threshold} label={label} /></div>
    </div>
  );
}

function HiddenNote({ reason }: { reason: string }) {
  const t = useT();
  return <span className="text-muted-foreground">{t(`national.hidden.${reason}`)}</span>;
}

function FigureTable({ rows, name, onOpen }: { rows: Figure[]; name: (f: Figure) => string; onOpen?: (f: Figure) => void }) {
  const t = useT();
  if (rows.length === 0) return <p className="text-muted-foreground">{t("national.noRows")}</p>;
  const sorted = [...rows].sort((a, b) => (a.grade ?? 0) - (b.grade ?? 0) || name(a).localeCompare(name(b)));
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("national.reaching")}>
      <table className="w-full text-sm">
        <thead className="text-muted-foreground">
          <tr>
            <th className="py-2 text-start">{t("national.group")}</th>
            <th className="ps-2 text-start">{t("national.reaching")}</th>
            <th className="ps-3 text-end">{t("national.schools")}</th>
            <th className="ps-3 text-end">{t("national.pupils")}</th>
            <th className="ps-3 text-end">{t("national.participation")}</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((f) => (
            <tr key={`${f.value}-${f.track}`} className="border-t border-hairline">
              <td className="py-2 pe-3">
                {onOpen && !f.hidden ? (
                  <button type="button" onClick={() => onOpen(f)} className="min-h-11 text-start underline">{name(f)}</button>
                ) : name(f)}
              </td>
              <td className="min-w-48 ps-2"><RangeCell f={f} /></td>
              <td className="ps-3 text-end tabular-nums">{f.hidden ? "–" : f.schools}</td>
              <td className="ps-3 text-end tabular-nums">{f.hidden ? "–" : f.pupils}</td>
              <td className="ps-3 text-end tabular-nums">
                {pct(f.participation)}
                {f.low_participation && <span className="block text-xs text-warning">{t("national.lowParticipation")}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function GapItem({ gap, levers, regions }: { gap: Gap; levers: Lever[]; regions: Record<string, { en: string; ar: string }> }) {
  const t = useT();
  const locale = useLocale() as Locale;
  const w = gap.where;
  const where = w.breakdown === "region" && w.value ? (regions[w.value]?.[locale] ?? w.value)
    : w.breakdown === "curriculum" ? t(`national.curriculum.${w.value}`)
    : w.breakdown === "voucher" ? t(w.value === "true" ? "national.voucherYes" : "national.voucherNo")
    : t("national.nationwide");
  const std = gap.standard;
  const mine = levers.filter((l) => gap.levers.includes(l.id));
  return (
    <li className="border-t border-hairline pt-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-semibold text-heading">
          <span className="tabular-nums text-muted-foreground">{gap.order}. </span>
          {t(`national.gap.${camel(gap.kind)}`, { where, grade: w.grade ?? "" })}
        </h3>
        <span className="text-sm tabular-nums text-muted-foreground">{t("national.affected", { n: gap.pupils_affected, of: gap.pupils })}</span>
      </div>
      {std && (
        <p className="mt-1 text-sm">
          <span className="font-mono text-xs text-muted-foreground" dir="ltr">{std.code} </span>
          <span lang="ar" dir="rtl" className="line-clamp-2" title={std.title_ar}>{std.title_ar}</span>
        </p>
      )}
      <p className="mt-2 text-sm tabular-nums">
        {t("national.gapFigure", { v: pct(gap.figure.reaching), r: range(gap.figure.reaching_lower, gap.figure.reaching_upper) || "–" })}
        {gap.compared_with && ` · ${t("national.comparedWith", { v: pct(gap.compared_with.reaching) })}`}
        {gap.certainty === "borderline" && ` · ${t("national.borderline")}`}
        {gap.trend?.widening && ` · ${t("national.widening", { v: points(gap.trend.change) })}`}
      </p>
      {gap.pointers.length > 0 && (
        <ul className="mt-2 list-disc ps-5 text-sm text-muted-foreground">
          {gap.pointers.map((p) => <li key={p.kind}>{t(`national.pointer.${camel(p.kind)}`, { n: p.weak?.length ?? 0, of: p.of ?? 0 })}</li>)}
        </ul>
      )}
      {mine.length > 0 && (
        <details className="mt-2 text-sm">
          <summary className="min-h-11 cursor-pointer content-center underline">{t("national.levers", { n: mine.length })}</summary>
          <ul className="mt-2 flex flex-col gap-2">
            {mine.map((l) => (
              <li key={l.id}>
                <span className="font-semibold text-heading">{locale === "ar" ? l.title_ar : l.title_en}</span>
                {l.rasikh_can_supply && <span className="ms-2 rounded-full border border-primary px-2 text-xs text-primary">{t("national.rasikhCanSupply")}</span>}
                <span className="block text-muted-foreground">{locale === "ar" ? l.detail_ar : l.detail_en}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </li>
  );
}

function Method({ release }: { release: ReleaseHeader }) {
  const t = useT();
  const locale = useLocale() as Locale;
  const left = Object.entries(release.schools_left_out);
  return (
    <Card>
      <h2 className="mb-2 text-xl font-semibold text-heading">{t("national.method")}</h2>
      <ul className="flex flex-col gap-1 text-sm text-muted-foreground">
        <li>{t("national.methodSource")}</li>
        <li>{t("national.methodHide", { p: Number(release.settings["national.min_pupils"]), s: Number(release.settings["national.min_schools"]) })}</li>
        <li>{t("national.methodSchools", { n: release.schools_included })}{left.length > 0 && ` ${t("national.leftOut", { n: left.reduce((a, [, v]) => a + v, 0) })}`}</li>
        <li>{release.equating_note[locale]}</li>
        <li dir="ltr" className="text-start font-mono text-xs">{release.method_version} · {release.gaps_version} · v{release.version}</li>
      </ul>
    </Card>
  );
}

function RegionPanel({ calls, releaseId, regionId, grade, onClose }: { calls: NationalCalls; releaseId: string; regionId: string; grade: number; onClose: () => void }) {
  const t = useT();
  const locale = useLocale() as Locale;
  const [view, setView] = useState<RegionView | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    calls.region(releaseId, regionId, grade).then(setView, (e) => setError(e instanceof ApiError ? e.message : t("national.loadFailed")));
  }, [calls, releaseId, regionId, grade, t]);
  if (error) return <ErrorNote message={error} />;
  if (!view) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const threshold = Number(view.release.settings["national.weak_standard_reaching_pct"] ?? 40) / 100;
  const weak = view.standards.filter((s) => s.weak);
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-3xl font-semibold text-heading">{view.region.label[locale]}</h2>
        <button type="button" onClick={onClose} className="min-h-11 underline">{t("national.backToNation")}</button>
      </div>
      <Card>
        {view.figure && !view.figure.hidden ? <Headline f={view.figure} /> : <p className="text-muted-foreground">{t("national.hiddenFigure")}</p>}
        <p className="text-sm">
          {t("national.nationIs", { v: pct(view.nation?.reaching) })}
          {view.change && ` · ${t("national.changePts", { v: points(view.change.change) })} `}
          <DirectionTag d={view.direction} />
        </p>
      </Card>
      <Card>
        <h3 className="mb-1 text-xl font-semibold text-heading">{t("national.weakInRegion")}</h3>
        {weak.length === 0 ? <p className="text-muted-foreground">{t("national.noneWeak")}</p> : (
          <ul className="flex flex-col gap-2 text-sm">
            {weak.map((s) => (
              <li key={`${s.grade}-${s.standard_id}`} className="flex flex-col gap-1">
                <span className="line-clamp-2" title={s.standard?.title_ar}><span className="font-mono text-xs text-muted-foreground" dir="ltr">{s.standard?.code} </span><span lang="ar" dir="rtl">{s.standard?.title_ar}</span></span>
                <RangeCell f={s} threshold={threshold} />
              </li>
            ))}
          </ul>
        )}
      </Card>
      {view.schools && (
        <Card>
          <h3 className="mb-1 text-xl font-semibold text-heading">{t("national.schoolsInRegion")}</h3>
          <p className="mb-3 text-sm text-muted-foreground">{t("national.schoolsIntro")}</p>
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("national.schoolsInRegion")}>
            <table className="w-full text-sm">
              <thead className="text-muted-foreground">
                <tr><th className="py-2 text-start">{t("national.school")}</th><th className="text-start">{t("national.reaching")}</th><th className="text-start">{t("national.sinceLast")}</th><th className="text-end">{t("national.participation")}</th></tr>
              </thead>
              <tbody>
                {view.schools.map((s) => (
                  <tr key={s.value} className="border-t border-hairline">
                    <td className="py-2 pe-3">{labelOf(s, locale)}</td>
                    <td className="min-w-48"><RangeCell f={s} /></td>
                    <td>{s.change ? <span className="tabular-nums">{points(s.change.change)} </span> : "–"}<DirectionTag d={s.direction} /></td>
                    <td className="text-end tabular-nums">
                      {pct(s.participation)}
                      {s.low_participation && <span className="block text-xs text-warning">{t("national.lowParticipation")}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
      <Card>
        <h3 className="mb-2 text-xl font-semibold text-heading">{t("national.regionLevers")}</h3>
        <ul className="flex flex-col gap-2 text-sm">
          {view.levers.map((l) => (
            <li key={l.id}><span className="font-semibold text-heading">{locale === "ar" ? l.title_ar : l.title_en}</span><span className="block text-muted-foreground">{locale === "ar" ? l.detail_ar : l.detail_en}</span></li>
          ))}
        </ul>
      </Card>
    </>
  );
}
