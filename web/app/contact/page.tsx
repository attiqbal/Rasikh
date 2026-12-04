import type { ReactNode } from "react";
import type { Metadata } from "next";
import { pageMeta } from "@/lib/site";
import { ClosingCta, PageHero, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = pageMeta("/contact", "Contact Examutor", "How to reach Examutor support and the privacy team, and what to include in your message so we can help quickly.");

const link = "font-medium text-primary underline underline-offset-4";

const topics: { title: string; body: ReactNode }[] = [
  {
    title: "Help with your account or a package",
    body: (
      <>
        Write to <a href="mailto:support@examutor.com" className={link}>support@examutor.com</a> from the email address on your account. Say which
        student and which package or exam it is about, and what you saw on screen. Never send your password or card number.
      </>
    ),
  },
  {
    title: "A refund",
    body: (
      <>
        Write to <a href="mailto:support@examutor.com" className={link}>support@examutor.com</a> from your account email and say which package you
        bought. The rule is in section 9 of our <a href="/legal/terms" className={link}>terms of service</a>.
      </>
    ),
  },
  {
    title: "A question that looks wrong",
    body: <>During a mock, use Ask the examiner and it reaches us without leaving the test. Otherwise write to support and give the exam, the section and the question number.</>,
  },
  {
    title: "Your data and privacy",
    body: (
      <>
        To see, export or delete your data, use Privacy in your account. For anything else, write to{" "}
        <a href="mailto:privacy@examutor.com" className={link}>privacy@examutor.com</a>. See the <a href="/legal/privacy" className={link}>privacy policy</a>.
      </>
    ),
  },
];

export default function Contact() {
  return (
    <SitePage current="/contact">
      <PageHero eyebrow="Contact" title={<>Talk to a <span className="text-pulse">person</span></>}>
        <p>Examutor is run by a small team. Email is the way to reach us, and every message is read.</p>
      </PageHero>
      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="topics-title">
        <div className="mx-auto max-w-4xl">
          <SectionTitle id="topics-title" eyebrow="Who to write to">What do you need?</SectionTitle>
          <ul className="mt-12 grid gap-4 md:grid-cols-2">
            {topics.map((t) => (
              <li key={t.title} className="band-dark rounded-[var(--radius-lg)] p-6 md:p-8">
                <h3 className="font-display text-3xl leading-[0.9]">{t.title}</h3>
                <p className="mt-4 leading-relaxed text-foreground">{t.body}</p>
              </li>
            ))}
          </ul>
          <p className="mt-10 text-center text-sm text-muted-foreground">
            Examutor is a trading name of Maiz AI Ltd, registered in England and Wales (company number 17579512), 20 Wenlock Road, London N1 7GU.
          </p>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
