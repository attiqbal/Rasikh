"use client";

// How Rasikh uses AI (Rasikh B9): every AI feature, who may use it, what is sent, what never is,
// and who decides. The list comes from the server's own register, so nothing can be left out.

import { ErrorNote } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { get } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

type Feature = { key: string; notice: { en: string; ar: string } };
const ROWS = ["what", "who", "sent", "control"] as const;

export default function AiUse() {
  const t = useT();
  const locale = useLocale();
  const { data, error } = useLoad(() => get<Feature[]>("/ai/features"), []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("aiUse.title")} intro={t("aiUse.intro")} back={{ href: "/app/privacy", label: t("aiUse.back") }} />
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("aiUse.rules")}</h2>
        <ul className="flex list-disc flex-col gap-1 ps-5">{(["never", "decides", "checked", "off"] as const).map((k) => <li key={k}>{t(`aiUse.rule.${k}`)}</li>)}</ul>
      </Surface>
      <ErrorNote message={error} />
      {data?.map((f) => (
        <Surface key={f.key} className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t(`aiUse.feature.${camel(f.key)}.name`)}</h2>
          <dl className="flex flex-col gap-2">
            {ROWS.map((r) => <div key={r}><dt className="text-sm font-medium text-heading">{t(`aiUse.${r}`)}</dt><dd>{t(`aiUse.feature.${camel(f.key)}.${r}`)}</dd></div>)}
            <div><dt className="text-sm font-medium text-heading">{t("aiUse.notice")}</dt><dd>{locale === "ar" ? f.notice.ar : f.notice.en}</dd></div>
          </dl>
        </Surface>
      ))}
    </div>
  );
}
