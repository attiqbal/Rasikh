"use client";

// A pupil's own portfolio in one class (B5). Where the school lets pupils add work, it waits for
// the teacher before the family sees it.

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { AddToPortfolio, PortfolioItems } from "@/components/families/portfolio";
import { useT } from "@/components/i18n-provider";
import { portfolioApi } from "@/lib/family";
import { useLoad } from "@/lib/use-load";

export default function MyPortfolio({ params }: { params: Promise<{ cls: string }> }) {
  const { cls } = use(params);
  const t = useT();
  const { data, error, act, reload } = useLoad(() => portfolioApi.list(cls, null), [cls]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.portfolio.mine")} back={{ href: "/app/pupil", label: t("screens.backToLearning") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <PortfolioItems items={data.items} view="pupil" act={act} />
          {data.can_add && <AddToPortfolio cls={cls} pupil={null} mediaAllowed={data.media_consent === "given"} onDone={reload} />}
        </>
      )}
    </div>
  );
}
