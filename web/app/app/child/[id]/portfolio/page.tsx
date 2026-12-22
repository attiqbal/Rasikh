"use client";

// A parent's view of their child's portfolio (B5), with their agreement to photos, audio and
// video. Taking the agreement back deletes those files.

import { use, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { PortfolioItems } from "@/components/families/portfolio";
import { useT } from "@/components/i18n-provider";
import { portfolioApi } from "@/lib/family";
import { useLoad } from "@/lib/use-load";

export default function ChildPortfolio({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => portfolioApi.child(id), [id]);
  const [sure, setSure] = useState(false);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.portfolio.title")} intro={t("b5.portfolio.familyIntro")} back={{ href: `/app/child/${id}`, label: t("b5.week.back") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <Card>
            <h2 className="mb-2 text-xl font-semibold text-heading">{t("b5.portfolio.consentTitle")}</h2>
            <p className="mb-4 text-muted-foreground">{t(`b5.portfolio.consent.${data.media_consent ?? "none"}`)}</p>
            {data.media_consent === "given" ? (sure ? (
              <div className="flex flex-col gap-3">
                <p>{t("b5.portfolio.withdrawWarning")}</p>
                <div className="flex flex-wrap gap-2">
                  <Btn tone="danger" onClick={async () => { await act(() => portfolioApi.consent(id, false)); setSure(false); }}>{t("b5.portfolio.withdrawYes")}</Btn>
                  <Btn tone="quiet" onClick={() => setSure(false)}>{t("screens.cancel")}</Btn>
                </div>
              </div>
            ) : <Btn tone="outline" onClick={() => setSure(true)}>{t("b5.portfolio.withdraw")}</Btn>)
              : <Btn onClick={() => act(() => portfolioApi.consent(id, true))}>{t("b5.portfolio.agree")}</Btn>}
          </Card>
          <PortfolioItems items={data.items} view="family" act={act} />
        </>
      )}
    </div>
  );
}
