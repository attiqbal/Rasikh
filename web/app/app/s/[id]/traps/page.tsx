"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, type MyTraps } from "@/lib/api";
import { Bar } from "@/components/progress";
import { PageTitle } from "@/components/app-nav";
import { Card, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// "Traps that catch me": counts from the student's own practice answers. A study aid, not a score.
export default function MyTrapsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [data, setData] = useState<MyTraps | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<MyTraps>(`/students/${id}/traps`)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : t("myTraps.loadFailed")));
  }, [id, t]);

  if (error) return <ErrorNote message={error} />;
  if (!data) return <p>{t("common.loading")}</p>;
  const caught = data.traps.filter((x) => x.caught > 0);
  const top = data.traps.filter((x) => data.top.includes(x.code));
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: t("skills.practice"), href: `/app/s/${id}/practice` }} title={t("hub.myTraps")}>{t("myTraps.intro")}</PageTitle>
      <Card className="flex flex-col gap-3 border-primary">
        <h2 className="font-display text-2xl leading-[0.95]">{t("hub.spot")}</h2>
        <p className="text-sm text-muted-foreground">
          {t("myTraps.spotBlurb")}
        </p>
        <a href={`/app/s/${id}/spot`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
          {t("myTraps.play")}
        </a>
      </Card>
      {top.length > 0 && (
        <Card className="flex flex-col gap-2">
          <h2 className="font-display text-2xl leading-[0.95]">{t("myTraps.top")}</h2>
          <p className="text-sm text-muted-foreground">{t("myTraps.topBlurb", { n: data.min_caught })}</p>
          <ul className="flex flex-col gap-2">
            {top.map((x) => (
              <li key={x.code}>
                <TrapLink row={x} />
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-2xl leading-[0.95]">{t("myTraps.all")}</h2>
        {caught.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {t("myTraps.none")}
          </p>
        ) : (
          <ul className="flex flex-col gap-4">
            {caught.map((x) => (
              <li key={x.code} className="flex flex-col gap-1">
                <div className="flex justify-between gap-2 text-sm">
                  <TrapLink row={x} />
                  <span className="shrink-0 tabular-nums">{t("myTraps.caught", { n: x.caught, of: x.offered })}</span>
                </div>
                <Bar value={x.caught} max={Math.max(x.offered, 1)} label={t("myTraps.caughtYou", { name: x.name ?? x.code })} />
                {x.spot_asked > 0 && (
                  <p className="text-xs text-muted-foreground">{t("myTraps.spotted", { n: x.spot_named, of: x.spot_asked })}</p>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className="text-xs text-muted-foreground">
          {t("myTraps.countsFrom")}
        </p>
      </Card>
      <a href="/app/traps" className="font-semibold text-primary underline">{t("myTraps.browse")}</a>
    </div>
  );
}

function TrapLink({ row }: { row: MyTraps["traps"][number] }) {
  const t = useT();
  if (!row.has_page) return <span className="font-semibold">{t("myTraps.soon")}</span>;
  return (
    <a href={`/app/traps/${row.code}`} className="font-semibold text-primary underline">
      {row.name}
    </a>
  );
}
