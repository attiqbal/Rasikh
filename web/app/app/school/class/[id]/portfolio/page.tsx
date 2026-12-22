"use client";

// Class portfolios for staff (B5): what pupils added and is waiting, then one pupil at a time.

import { use, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead, Select } from "@/components/ui/page";
import { AddToPortfolio, PortfolioItems } from "@/components/families/portfolio";
import { useT } from "@/components/i18n-provider";
import { portfolioApi } from "@/lib/family";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function ClassPortfolio({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(async () => {
    const [klass, pending] = await Promise.all([schoolsApi.klass(id), portfolioApi.pending(id)]);
    return { klass, pending };
  }, [id]);
  const [pupil, setPupil] = useState("");
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.portfolio.title")} intro={t("b5.portfolio.staffIntro")} back={{ href: `/app/school/class/${id}/families`, label: t("b5.families.back") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.pending.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="text-xl font-semibold text-heading">{t("b5.portfolio.pending", { n: data.pending.length })}</h2>
              <PortfolioItems items={data.pending} view="staff" act={act} names={new Map(data.klass.pupils.map((p) => [p.id, p.display_name]))} />
            </section>
          )}
          <div className="max-w-sm">
            <Select label={t("b5.portfolio.choose")} value={pupil} onChange={(e) => setPupil(e.target.value)}>
              <option value="">{t("b5.portfolio.choosePupil")}</option>
              {data.klass.pupils.map((p) => <option key={p.id} value={p.id}>{p.display_name}</option>)}
            </Select>
          </div>
          {pupil && <One key={pupil} cls={id} pupil={pupil} />}
        </>
      )}
    </div>
  );
}

function One({ cls, pupil }: { cls: string; pupil: string }) {
  const { data, error, act, reload } = useLoad(() => portfolioApi.list(cls, pupil), [cls, pupil]);
  return (
    <>
      <ErrorNote message={error} />
      {data && <AddToPortfolio cls={cls} pupil={pupil} mediaAllowed={data.media_consent === "given"} onDone={reload} />}
      {data && <PortfolioItems items={data.items} view="staff" act={act} />}
    </>
  );
}
