import type { Metadata } from "next";
import type { ReactNode } from "react";
import { PageHero, SectionTitle, SitePage } from "@/components/marketing";
import { richT } from "@/components/rich-t";
import { getT } from "@/lib/i18n-server";
import { pageMeta } from "@/lib/site";

// Help for everyone who uses Rasikh through a school. It is the Help link in the same place on
// every signed-in school screen (WCAG 2.2, 3.2.6), so it answers "who can fix this for me?" first.
export const metadata: Metadata = pageMeta("/help", "Help", "Who to ask when you cannot sign in, cannot see your child or your classes, are worried about someone, or something does not work.");

const link = "font-medium text-primary underline underline-offset-4";

export default async function Help() {
  const t = await getT();
  const cases: { key: string; body?: ReactNode }[] = [
    { key: "worry", body: t("help.worry.body", { safety: t("protection.parent.title") }) },
    { key: "pupilSignIn" },
    { key: "parent" },
    { key: "staff" },
    { key: "password", body: richT(t("help.password.body"), { reset: <a href="/reset-password" className={link}>{t("help.password.reset")}</a> }) },
    { key: "privacy" },
    { key: "wrong", body: richT(t("help.wrong.body"), { email: <a href="mailto:support@examutor.com" dir="ltr" className={link}>support@examutor.com</a> }) },
  ];
  return (
    <SitePage current="/help">
      <PageHero eyebrow={t("help.eyebrow")} title={richT(t("help.title"), { word: <span className="text-pulse">{t("help.titleWord")}</span> })}>
        <p>{t("help.intro")}</p>
      </PageHero>
      <section className="band-cream px-4 py-16 sm:px-6 md:py-24" aria-labelledby="cases-title">
        <div className="mx-auto max-w-5xl">
          <SectionTitle id="cases-title" eyebrow={t("help.whatEyebrow")}>{t("help.what")}</SectionTitle>
          <ul className="mt-12 grid gap-4 md:grid-cols-2">
            {cases.map((c) => (
              <li key={c.key} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="text-2xl font-semibold leading-tight">{t(`help.${c.key}.title`)}</h3>
                <p className="mt-3 leading-relaxed text-foreground">{c.body ?? t(`help.${c.key}.body`)}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </SitePage>
  );
}
