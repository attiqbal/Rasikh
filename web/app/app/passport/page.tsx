"use client";

// The pupil's learner passport and exam preparation (Rasikh 2031, B10). Badges record Qatar
// curriculum standards a teacher checked; they are never qualifications. Exam preparation shows
// guidance only, never a predicted grade. Built on B12's design-system surfaces.

import { useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { b10Api, type MyPrep, type PassportBadge } from "@/lib/b10";
import { schoolsApi } from "@/lib/schools";

export default function PassportPage() {
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b10.passport.title"));
  const [badges, setBadges] = useState<PassportBadge[] | null>(null);
  const [prep, setPrep] = useState<MyPrep | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const me = await schoolsApi.me();
        if (!me.pupil) {
          setError(t("rasikh.pupil.notAPupil"));
          return;
        }
        setBadges(await b10Api.passport(me.pupil.id));
        try {
          setPrep(await b10Api.myPrep());
        } catch (e) {
          if (!(e instanceof ApiError && e.status === 404)) throw e;
        }
      } catch {
        setError(t("rasikh.loadFailed"));
      }
    })();
  }, [t]);

  const name = (ar: string | null, en: string | null) => (locale === "ar" ? ar ?? en : en ?? ar) ?? "";
  const date = (iso: string) => new Date(iso).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB");

  return (
    <div className="flex flex-col gap-8">
      <Link href="/app/pupil" className="w-fit text-sm underline">{t("rasikh.pupil.backHome")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b10.passport.title")}</h1>
      <p className="max-w-prose text-muted-foreground">{t("b10.passport.intro")}</p>
      <ErrorNote message={error} />

      <section aria-labelledby="badges" className="flex flex-col gap-3">
        <h2 id="badges" className="text-2xl font-semibold text-heading">{t("b10.passport.badges")}</h2>
        {badges === null && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
        {badges?.length === 0 && <p className="text-muted-foreground">{t("b10.passport.none")}</p>}
        <ul className="grid gap-3 sm:grid-cols-2">
          {badges?.map((b) => (
            <li key={b.id}>
              <Surface className="p-4">
                <p className="text-lg font-semibold text-heading">{name(b.name_ar, b.name_en)}</p>
                <p className="text-sm text-muted-foreground" dir="ltr">{b.standard_code}</p>
                <p className="mt-2 text-sm">
                  {t("b10.passport.checkedBy", { how: t(`b10.passport.source.${b.evidence_source}`), date: date(b.awarded_at) })}
                </p>
                <a href={b10Api.credentialUrl(b.id)} className="mt-3 inline-flex min-h-11 items-center text-sm underline" download>
                  {t("b10.passport.download")}
                </a>
              </Surface>
            </li>
          ))}
        </ul>
        <p className="text-sm text-muted-foreground">{t("b10.passport.notQualification")}</p>
      </section>

      {prep && (
        <section aria-labelledby="prep" className="flex flex-col gap-3">
          <h2 id="prep" className="text-2xl font-semibold text-heading">{t("b10.prep.title")}</h2>
          <p className="max-w-prose">{locale === "ar" ? prep.guidance_ar : prep.guidance_en}</p>
          {prep.courses.length === 0 && <p className="text-muted-foreground">{t("b10.prep.none")}</p>}
          <ul className="flex flex-col gap-2">
            {prep.courses.map((c) => (
              <li key={c.exam_code}>
                <Link href={`/app/s/${c.student_profile_id}`} className="inline-flex min-h-11 items-center underline">
                  {t("b10.prep.open", { exam: locale === "ar" ? c.name_ar : c.name_en })}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
