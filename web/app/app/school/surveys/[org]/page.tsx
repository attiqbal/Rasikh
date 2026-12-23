"use client";

// Anonymous parent and pupil surveys for school leaders (B5): open one, and see results as
// counts once enough people have answered. Evidence for rating criteria 4.2 and 4.4.

import { use, useState } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { PageHead, Select, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { surveysApi, type SurveyResult } from "@/lib/family";
import { useLoad } from "@/lib/use-load";

const day = (offset: number) => new Date(Date.now() + offset * 86400000).toLocaleDateString("en-CA", { timeZone: "Asia/Qatar" });

export default function SchoolSurveys({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => surveysApi.results(org), [org]);
  const [audience, setAudience] = useState("parents");
  const [closes, setCloses] = useState(day(14));
  const [key, setKey] = useState(() => newKey("survey"));
  const [done, setDone] = useState(false);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.surveys.title")} intro={t("b5.surveys.staffIntro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <ErrorNote message={error} />
      <Card>
        <form className="flex flex-col gap-4" onSubmit={async (e) => {
          e.preventDefault();
          // Closes at the end of the chosen day in Qatar (UTC+3, no summer time).
          const ok = await act(() => surveysApi.open(org, { audience, opens_at: new Date().toISOString(), closes_at: `${closes}T23:59:00+03:00` }, key));
          setDone(ok); if (ok) setKey(newKey("survey"));
        }}>
          <h2 className="text-xl font-semibold text-heading">{t("b5.surveys.open")}</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label={t("b5.surveys.who")} value={audience} onChange={(e) => setAudience(e.target.value)}>
              <option value="parents">{t("b5.audience.parents")}</option><option value="pupils">{t("b5.audience.pupils")}</option>
            </Select>
            <Field label={t("b5.surveys.until")} type="date" required min={day(1)} max={day(41)} value={closes} onChange={(e) => setCloses(e.target.value)} />
          </div>
          {done && <p role="status">{t("b5.surveys.opened")}</p>}
          <Button type="submit" className="w-fit">{t("b5.surveys.openButton")}</Button>
        </form>
      </Card>
      {data?.length === 0 && <p className="text-muted-foreground">{t("b5.surveys.noResults")}</p>}
      {data?.map((s) => <Result key={s.id} s={s} />)}
    </div>
  );
}

function Result({ s }: { s: SurveyResult }) {
  const t = useT();
  const locale = useLocale();
  const when = useWhen();
  return (
    <Card>
      <h2 className="font-semibold text-heading">{t(`b5.audience.${s.audience}`)}</h2>
      <p className="mb-3 text-sm text-muted-foreground">{t("b5.surveys.period", { from: when(s.opens_at), to: when(s.closes_at), n: s.answered })}</p>
      {!s.items ? <p>{t("b5.surveys.tooFew", { n: s.min_group })}</p> : (
        <ul className="flex flex-col gap-3">
          {s.items.map((i) => {
            const pct = i.agree_share === null ? null : Math.round(i.agree_share * 100);
            return (
              <li key={i.key}>
                <p>{locale === "ar" ? i.ar : i.en}</p>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-surface-3" aria-hidden><div className="h-full bg-primary" style={{ width: `${pct ?? 0}%` }} /></div>
                <p className="text-sm text-muted-foreground">{pct === null ? t("b5.surveys.noAnswer") : t("b5.surveys.agree", { pct })}</p>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
