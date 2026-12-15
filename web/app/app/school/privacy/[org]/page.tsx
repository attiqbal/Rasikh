"use client";

// Live compliance status for school leaders (Rasikh 2031, B0): the NCSA permit, real pupils,
// pending consents, storage in Qatar, retention and open breaches. Each line says ok, to do or
// blocked, in words; colour is never the only signal (WCAG 1.4.1).

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { when } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { camelKey, privacyApi, type SchoolStatus } from "@/lib/privacy-b0";

const MARK = { ok: "✓", todo: "!", blocked: "✕" } as const;

export default function SchoolPrivacy({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b0.status.title"));
  const [data, setData] = useState<SchoolStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    privacyApi.status(org).then(setData, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [org, t]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b0.status.title")}</h1>
      <p className="text-muted-foreground">{t("b0.status.intro", { controller: data.controller })}</p>
      <Surface className="p-5">
        <ul className="flex flex-col gap-3">
          {data.checks.map((c) => (
            <li key={c.key} className="flex items-start gap-3">
              <span aria-hidden="true" className="w-6 text-center font-bold">{MARK[c.status]}</span>
              <span>
                <span className="font-semibold text-heading">{t(`b0.check.${camelKey(c.key)}`)}</span>{" "}
                <span className="text-sm">({t(`b0.state.${camelKey(c.status)}`)})</span>
                <span className="block text-sm text-muted-foreground">{t(`b0.checkHelp.${camelKey(c.key)}`)}</span>
              </span>
            </li>
          ))}
        </ul>
      </Surface>
      <p className="text-sm text-muted-foreground">{t("b0.status.updated", { at: when(data.at, locale) })}</p>
    </div>
  );
}
