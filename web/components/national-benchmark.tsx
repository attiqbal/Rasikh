"use client";

// A fair comparison for a school's leaders (Rasikh WS10): the country, schools with the same
// curriculum and the school's own region, for the periods the authority has published. Never
// another school by name.

import { Card } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note } from "@/components/rasikh";
import { benchmark } from "@/lib/national-api";
import type { Figure } from "@/lib/national";
import { useLoad } from "@/lib/use-load";

const pct = (x: number | null) => (x === null ? "–" : `${Math.round(x * 100)}%`);

export function NationalBenchmark({ org, year, subject }: { org: string; year: number; subject: string }) {
  const t = useT();
  const locale = useLocale();
  // A period with nothing published answers 404: leave it out.
  const { data } = useLoad(async () => (await Promise.all([1, 2, 3].map((n) => benchmark(org, subject, year, n).catch(() => null)))).flatMap((x) => (x && x.figures.length > 0 ? [x] : [])), [org, year, subject]);
  const name = (f: Figure) => (f.breakdown === "nation" ? t("benchmark.nation") : f.breakdown === "curriculum" ? t("benchmark.curriculum") : f.label ? (locale === "ar" ? f.label.ar : f.label.en) : t("benchmark.region"));
  if (!data) return null;
  return (
    <section aria-labelledby="bench" className="flex flex-col gap-3">
      <h2 id="bench" className="text-2xl font-semibold text-heading">{t("benchmark.title")}</h2>
      <Note>{t("benchmark.intro")}</Note>
      {data.length === 0 && <p className="text-muted-foreground">{t("benchmark.none")}</p>}
      {data.map(({ release, figures }) => {
        const grades = [...new Set(figures.map((f) => f.grade))].sort((a, b) => (a ?? -1) - (b ?? -1));
        return (
          <Card key={release.id}>
            <h3 className="mb-2 font-semibold text-heading">{locale === "ar" ? release.period.ar : release.period.en}</h3>
            <div className="flex flex-col gap-4">
              {grades.map((g) => (
                <div key={g ?? "all"}>
                  <h4 className="text-sm font-medium text-heading">{g === null ? t("benchmark.allGrades") : t("rasikh.reports.grade", { grade: g })}</h4>
                  <ul className="mt-1 flex flex-col gap-1">
                    {figures.filter((f) => f.grade === g).map((f) => (
                      <li key={`${f.breakdown}-${f.value}`}>
                        {name(f)}: {f.hidden ? <span className="text-muted-foreground">{t("benchmark.hidden")}</span> : t("benchmark.reaching", { share: pct(f.reaching), lo: pct(f.reaching_lower), hi: pct(f.reaching_upper), schools: f.schools ?? 0 })}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </Card>
        );
      })}
    </section>
  );
}
