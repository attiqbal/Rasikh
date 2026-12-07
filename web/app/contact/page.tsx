import type { Metadata } from "next";
import { OPERATOR, SITE_NAME, pageMeta } from "@/lib/site";
import { getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";
import { ClosingCta, PageHero, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = pageMeta("/contact", "Contact Examutor", "How to reach Examutor support and the privacy team, and what to include in your message so we can help quickly.");

const link = "font-medium text-primary underline underline-offset-4";

export default async function Contact() {
  const t = await getT();
  const support = <a href="mailto:support@examutor.com" dir="ltr" className={link}>support@examutor.com</a>;
  const topics = [
    { title: t("contact.account.title"), body: richT(t("contact.account.body"), { email: support }) },
    { title: t("contact.refund.title"), body: richT(t("contact.refund.body"), { email: support, terms: <a href="/legal/terms" className={link}>{t("site.footer.terms")}</a> }) },
    { title: t("contact.wrong.title"), body: t("contact.wrong.body") },
    {
      title: t("contact.data.title"),
      body: richT(t("contact.data.body"), {
        email: <a href="mailto:privacy@examutor.com" dir="ltr" className={link}>privacy@examutor.com</a>,
        policy: <a href="/legal/privacy" className={link}>{t("site.footer.privacy")}</a>,
      }),
    },
  ];
  return (
    <SitePage current="/contact">
      <PageHero eyebrow={t("contact.eyebrow")} title={richT(t("contact.title"), { person: <span className="text-pulse">{t("contact.person")}</span> })}>
        <p>{t("contact.intro", { site: SITE_NAME })}</p>
      </PageHero>
      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="topics-title">
        <div className="mx-auto max-w-4xl">
          <SectionTitle id="topics-title" eyebrow={t("contact.whoEyebrow")}>{t("contact.need")}</SectionTitle>
          <ul className="mt-12 grid gap-4 md:grid-cols-2">
            {topics.map((topic) => (
              <li key={topic.title} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="font-display text-3xl leading-[0.9]">{topic.title}</h3>
                <p className="mt-4 leading-relaxed text-foreground">{topic.body}</p>
              </li>
            ))}
          </ul>
          <p className="mt-10 text-center text-sm text-muted-foreground">
            {t("contact.operator", { site: SITE_NAME, name: OPERATOR.name, number: OPERATOR.number })}
          </p>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
