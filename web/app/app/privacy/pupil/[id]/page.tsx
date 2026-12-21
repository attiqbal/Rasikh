"use client";

// "My child's privacy" (Rasikh 2031, B0): for a linked parent or the school's leaders. Who saw
// this child's data and when, where it is stored, what is held, and a one-tap full copy. The
// server decides who may open it (anyone else gets 404) and logs school staff opening it.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { when } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { camelKey, heldByKind, privacyApi, type PrivacyView } from "@/lib/privacy-b0";

export default function PupilPrivacy({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b0.view.title"));
  const [data, setData] = useState<PrivacyView | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    privacyApi.view(id).then(setData, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const kinds = heldByKind(data.held);
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">
        {t("b0.view.heading", { name: data.pupil.display_name })}
      </h1>

      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b0.view.whereTitle")}</h2>
        <p>{locale === "ar" ? data.stored_in.ar : data.stored_in.en}</p>
        <p className="mt-2 text-sm text-muted-foreground">
          {t("b0.view.roles", { controller: data.controller ?? "", processor: data.processor })}
        </p>
      </Surface>

      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b0.view.heldTitle")}</h2>
        <ul className="flex flex-col gap-1">
          {Object.entries(kinds).map(([kind, n]) => (
            <li key={kind}>{t(`b0.kind.${kind}`)}: <span className="font-semibold">{n}</span></li>
          ))}
        </ul>
        <a href={privacyApi.exportUrl(id)} download className="mt-4 inline-flex min-h-11 items-center rounded-full bg-primary px-5 font-semibold text-primary-foreground underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2">
          {t("b0.view.download")}
        </a>
      </Surface>

      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b0.view.seenTitle", { days: data.seen_window_days })}</h2>
        {data.seen_by.length === 0 ? <p className="text-muted-foreground">{t("b0.view.seenNobody")}</p> : (
          <table className="w-full text-start text-sm">
            <caption className="sr-only">{t("b0.view.seenTitle", { days: data.seen_window_days })}</caption>
            <thead>
              <tr>
                <th scope="col" className="py-1 text-start">{t("b0.view.colWho")}</th>
                <th scope="col" className="py-1 text-start">{t("b0.view.colWhat")}</th>
                <th scope="col" className="py-1 text-start">{t("b0.view.colWhen")}</th>
              </tr>
            </thead>
            <tbody>
              {data.seen_by.map((s, i) => (
                <tr key={i} className="border-t border-border">
                  <td className="py-1">{s.you ? t("b0.view.you") : t(`b0.role.${camelKey(s.role)}`)}</td>
                  <td className="py-1">{whatLabel(t, s.what)}</td>
                  <td className="py-1">{when(s.last_at, locale)}{s.times > 1 ? ` · ${t("b0.view.times", { n: s.times })}` : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Surface>

      <p className="text-sm text-muted-foreground">{t("b0.view.rights")}</p>
    </div>
  );
}

// The access log stores a code such as "b3.gradebook"; show its translated label, or "Other
// records" for a code this screen does not know yet, never the raw code.
function whatLabel(t: (key: string) => string, code: string): string {
  const key = `b0.what.${code.replace(/[._]+(.)/g, (_m, c: string) => c.toUpperCase())}`;
  const label = t(key);
  return label === key ? t("b0.what.other") : label;
}
