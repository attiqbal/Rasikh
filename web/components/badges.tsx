"use client";

// Badges for standards a pupil secured in work a teacher checked (Rasikh 2031, B10), as the pupil
// and their parent see them. Never qualifications, never counted or compared.

import { useEffect, useState } from "react";
import { Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { b10Api, type PassportBadge } from "@/lib/b10";

export function useBadgeName() {
  const locale = useLocale();
  return (b: { name_ar: string | null; name_en: string | null }) => (locale === "ar" ? b.name_ar ?? b.name_en : b.name_en ?? b.name_ar) ?? "";
}

export function useBadgeDate() {
  const locale = useLocale();
  return (iso: string) => new Date(iso).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB");
}

export function BadgeList({ badges }: { badges: PassportBadge[] }) {
  const t = useT();
  const name = useBadgeName();
  const date = useBadgeDate();
  return (
    <>
      {badges.length === 0 && <p className="text-muted-foreground">{t("b10.passport.none")}</p>}
      <ul className="grid gap-3 sm:grid-cols-2">
        {badges.map((b) => (
          <li key={b.id}>
            <Surface className="p-4">
              <p className="text-lg font-semibold text-heading">{name(b)}</p>
              <p className="text-sm text-muted-foreground"><bdi dir="ltr">{b.standard_code}</bdi></p>
              <p className="mt-2 text-sm">{t("b10.passport.checkedBy", { how: t(`b10.passport.source.${b.evidence_source}`), date: date(b.awarded_at) })}</p>
              <a href={b10Api.credentialUrl(b.id)} className="mt-3 inline-flex min-h-11 items-center text-sm underline" download>{t("b10.passport.download")}</a>
            </Surface>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted-foreground">{t("b10.passport.notQualification")}</p>
    </>
  );
}

/** A parent's view of their child's badges; nothing at all until there is one. */
export function Badges({ pupil }: { pupil: string }) {
  const t = useT();
  const [badges, setBadges] = useState<PassportBadge[]>([]);
  useEffect(() => { b10Api.passport(pupil).then(setBadges, () => setBadges([])); }, [pupil]);
  if (badges.length === 0) return null;
  return (
    <section aria-labelledby="child-badges" className="flex flex-col gap-3">
      <h2 id="child-badges" className="text-2xl font-semibold text-heading">{t("badges.title")}</h2>
      <BadgeList badges={badges} />
    </section>
  );
}

/** Shown where a feature is off for the school, with the way to switch it on. */
export function SwitchedOff({ org }: { org: string }) {
  const t = useT();
  return <p className="text-muted-foreground">{t("connect.off")} <a href={`/app/school/settings/school/${org}`} className="underline">{t("school.settingsAndCalendar")}</a></p>;
}
