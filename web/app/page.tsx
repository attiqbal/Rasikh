import type { Metadata } from "next";
import type { ReactNode } from "react";
import { ChartNoAxesColumn, GraduationCap, Presentation, Users } from "lucide-react";
import { JsonLd } from "@/components/json-ld";
import { PrimaryButton, SchoolSiteFooter, SchoolSiteHeader, SecondaryButton, SectionTitle } from "@/components/marketing";
import { SendSignedInHome } from "@/components/returning-visitor";
import { richT } from "@/components/rich-t";
import { getT } from "@/lib/i18n-server";
import { SITE_DESCRIPTION, SITE_NAME, SITE_TAGLINE, pageMeta, siteJsonLd } from "@/lib/site";

// Signed-out home page: what Rasikh is for, who gets what, the promises no school can switch off,
// and how each person gets in. Every line here must be true of the app today. The SAT, GRE and
// GMAT courses have their own front page (app/exam-prep/page.tsx), linked from the footer.

const TITLE = `${SITE_NAME} راسخ: ${SITE_TAGLINE}`;
const home = pageMeta("/", TITLE, SITE_DESCRIPTION);
export const metadata: Metadata = {
  ...home,
  title: { absolute: TITLE },
  openGraph: { ...home.openGraph, title: TITLE },
  twitter: { ...home.twitter, title: TITLE },
};

const PEOPLE: { key: string; icon: ReactNode }[] = [
  { key: "pupils", icon: <GraduationCap /> },
  { key: "teachers", icon: <Presentation /> },
  { key: "families", icon: <Users /> },
  { key: "leaders", icon: <ChartNoAxesColumn /> },
];
const PROMISES = ["rank", "marks", "practice", "wellbeing"];
const WAYS_IN = ["pupil", "family", "staff"];

export default async function Home() {
  const t = await getT();
  return (
    <div className="relative overflow-x-clip">
      <JsonLd data={siteJsonLd()} />
      <SendSignedInHome />
      <SchoolSiteHeader />
      <main id="main">
        <section className="band-dark -mt-20 px-4 pb-20 pt-32 text-center sm:px-6 md:pb-28 md:pt-44" aria-labelledby="hero-title">
          <p className="eyebrow inline-flex items-center rounded-full border-2 border-primary px-4 py-2 text-heading">{t("home.eyebrow")}</p>
          <h1 id="hero-title" className="mx-auto mt-8 max-w-5xl font-display text-[3rem] uppercase leading-[0.9] tracking-[-0.04em] sm:text-[5.5rem] lg:text-[7.5rem]">
            {richT(t("home.title"), { word: <span className="text-pulse">{t("home.titleWord")}</span> })}
          </h1>
          <p className="mx-auto mt-8 max-w-[38rem] text-lg leading-relaxed text-foreground md:text-xl">{t("home.intro")}</p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <PrimaryButton href="/pupil-sign-in">{t("home.pupilSignIn")}</PrimaryButton>
            <SecondaryButton href="/sign-in">{t("home.signIn")}</SecondaryButton>
          </div>
        </section>

        <section className="band-cream px-4 py-16 sm:px-6 md:py-24" aria-labelledby="who-title">
          <div className="mx-auto max-w-6xl">
            <SectionTitle id="who-title" eyebrow={t("home.whoEyebrow")}>{t("home.whoTitle")}</SectionTitle>
            <ul className="mt-12 grid gap-4 md:grid-cols-2">
              {PEOPLE.map((p) => (
                <li key={p.key} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                  <span aria-hidden className="grid size-12 place-items-center rounded-[14px] bg-primary text-primary-foreground [&_svg]:size-6">{p.icon}</span>
                  <h3 className="mt-5 font-display text-3xl leading-[0.95]">{t(`home.${p.key}.title`)}</h3>
                  <p className="mt-3 leading-relaxed text-foreground">{t(`home.${p.key}.body`)}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="band-dark px-4 py-16 sm:px-6 md:py-24" aria-labelledby="promise-title">
          <div className="mx-auto max-w-4xl">
            <SectionTitle id="promise-title" eyebrow={t("home.promiseEyebrow")}>{t("home.promiseTitle")}</SectionTitle>
            <ul className="mt-12 flex flex-col">
              {PROMISES.map((k) => (
                <li key={k} className="border-t border-hairline py-5 text-lg leading-relaxed text-heading md:text-xl">{t(`home.promise.${k}`)}</li>
              ))}
            </ul>
          </div>
        </section>

        <section className="band-lilac px-4 py-16 sm:px-6 md:py-24" aria-labelledby="join-title">
          <div className="mx-auto max-w-4xl">
            <SectionTitle id="join-title" eyebrow={t("home.joinEyebrow")}>{t("home.joinTitle")}</SectionTitle>
            <ol className="mt-12 grid gap-4 md:grid-cols-3">
              {WAYS_IN.map((k) => (
                <li key={k} className="rounded-[var(--radius-lg)] bg-card p-6 leading-relaxed text-heading">{t(`home.join.${k}`)}</li>
              ))}
            </ol>
            <div className="mt-10 flex flex-wrap justify-center gap-3">
              <PrimaryButton href="/sign-up?as=school">{t("home.join.cta")}</PrimaryButton>
              <SecondaryButton href="/help">{t("home.join.help")}</SecondaryButton>
            </div>
          </div>
        </section>
      </main>
      <SchoolSiteFooter />
    </div>
  );
}
