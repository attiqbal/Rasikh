"use client";

// Individual educational plans (B6, LIC-7), for the school's welfare team, who write them, and its
// leaders, who can read them. The list carries no detail of a pupil's need beyond its area.

import { use, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Select, Tick } from "@/components/ui/page";
import { Note, day } from "@/components/rasikh";
import { PupilSelect, useSaySupport } from "@/components/support/bits";
import { useLocale, useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { schoolsApi } from "@/lib/schools";
import { NEED_AREAS, plansApi, type NeedArea } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

export default function Plans({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  const [ended, setEnded] = useState(false);
  const { data, error } = useLoad(() => plansApi.school(org), [org]);
  const school = useLoad(() => schoolsApi.school(org), [org]).data;
  const shown = (data ?? []).filter((p) => ended || p.status !== "ended");
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("plans.title")} intro={t("plans.intro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <section aria-labelledby="plan-list" className="flex flex-col gap-3">
          <h2 id="plan-list" className="text-xl font-semibold text-heading">{t("plans.list", { n: shown.length })}</h2>
          {data.some((p) => p.status === "ended") && <Tick label={t("plans.showEnded")} checked={ended} onChange={setEnded} />}
          {shown.length === 0 ? <Card><p className="text-muted-foreground">{t("plans.none")}</p></Card> : (
            <ul className="flex flex-col gap-3">
              {shown.map((p) => (
                <li key={p.plan_id} className="rounded-lg bg-card p-5">
                  <Link href={`/app/school/plans/plan/${p.plan_id}`} className="inline-flex min-h-11 items-center font-semibold text-heading underline">{p.pupil}</Link>
                  <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
                    <span className="rounded-full border border-border px-2">{t(`plans.status.${p.status}`)}</span>
                    <span>{t(`plans.need.${camel(p.need_area)}`)}</span>
                    {p.voucher && <span>{t("plans.voucher")}</span>}
                    {p.review_on && <span>{t("plans.reviewOn", { date: day(p.review_on, locale) })}</span>}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {data && school?.my_roles.includes("welfare_team") && <NewPlan org={org} />}
    </div>
  );
}

function NewPlan({ org }: { org: string }) {
  const t = useT();
  const say = useSaySupport();
  const router = useRouter();
  const [pupil, setPupil] = useState("");
  const [need, setNeed] = useState<NeedArea>("learning");
  const [voucher, setVoucher] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const key = useMemo(() => newKey("new-plan"), []);
  async function start() {
    setError(null);
    try { router.push(`/app/school/plans/plan/${(await plansApi.create(org, { pupil_id: pupil, voucher, need_area: need }, `${key}-${pupil.slice(0, 8)}`)).plan_id}`); }
    catch (e) { setError(say(e)); }
  }
  return (
    <Card>
      <h2 className="mb-4 text-xl font-semibold text-heading">{t("plans.newTitle")}</h2>
      <div className="flex flex-col gap-4">
        <PupilSelect org={org} value={pupil} onChange={setPupil} />
        <Select label={t("plans.needLabel")} hint={t("plans.needHint")} value={need} onChange={(e) => setNeed(e.target.value as NeedArea)}>
          {NEED_AREAS.map((n) => <option key={n} value={n}>{t(`plans.need.${camel(n)}`)}</option>)}
        </Select>
        <Tick label={t("plans.voucherTick")} checked={voucher} onChange={setVoucher} />
        <ErrorNote message={error} />
        <span><Btn disabled={!pupil} onClick={start}>{t("plans.start")}</Btn></span>
        <Note>{t("plans.consentNote")}</Note>
      </div>
    </Card>
  );
}
