import type { Metadata } from "next";
import { faqJsonLd, pageMeta } from "@/lib/site";
import { JsonLd } from "@/components/json-ld";
import { Check, Minus, Plus } from "lucide-react";
import { AddOnRows, PackageCards } from "@/components/packages";
import { CodeBox } from "@/components/code-box";
import { ClosingCta, SitePage } from "@/components/marketing";
import { loadOffer, usd } from "@/lib/packages";

export const metadata: Metadata = pageMeta("/packages", "Packages and prices", "Start free. Sprint, Prep and Mastery study plans are one payment, never a subscription. Add the AI tutor or use a voucher code.");

// Prices come from the server (Admin edits them); one-time passes, no founding offer, voucher
// codes for gifts and scholarships (docs/product/PRICING.md, approved by Atif 2026-11-05).

// What a free account has and what a plan adds. Only lists what the app does today.
const rows: { label: string; free: boolean; plan: boolean }[] = [
  { label: "Practice questions with explanations", free: true, plan: true },
  { label: "Lessons and short videos for every skill", free: true, plan: true },
  { label: "Full mock exams with a results breakdown", free: true, plan: true },
  { label: "Skill map, streaks and flashcards", free: true, plan: true },
  { label: "Trap guide and Spot the trap", free: true, plan: true },
  { label: "A day-by-day schedule to your test date", free: false, plan: true },
  { label: "Mocks placed at the right moments in your schedule", free: false, plan: true },
  { label: "Catch-up list when you miss a day", free: false, plan: true },
];

export default async function Packages() {
  const { packages, siblingsPercent } = await loadOffer();
  const plans = packages.filter((p) => p.kind === "plan");
  const cheapest = plans.length ? Math.min(...plans.map((p) => p.price_cents)) : 0;
  const faqs = [
    {
      q: "Is this a subscription?",
      a: "No. Each plan is one payment for a set time, and nothing renews by itself. When it ends, your account, progress and everything free stay as they are.",
    },
    {
      q: "What stays free?",
      a: "Everything that is learning material: every practice question and explanation, all lessons and videos, full mock exams, the skill map, flashcards and the built-in tutor. A plan adds the day-by-day schedule to your test date.",
    },
    {
      q: "How do voucher codes work?",
      a: "Type the code in the box on this page or under Packages and codes in your account, and pick the student it is for. A code that covers the whole price unlocks the package straight away. A code for part of the price is taken off at checkout.",
    },
    {
      q: "When can I pay?",
      a: `Now. Plans start from ${usd(cheapest)}. Sign in, open Packages and codes, pick the student and pay by card. Payment is handled by Stripe, so Examutor never sees your card details.`,
    },
    // Only shown while the owner has the siblings discount switched on in Admin.
    ...(siblingsPercent > 0
      ? [{
          q: "Is there a siblings discount?",
          a: `Yes, and you do not need a code. Once one student on a parent account has bought a study plan or the AI tutor, every other student on the same account gets ${siblingsPercent}% off any study plan and any AI tutor package. The lower price shows when you pick that student under Packages and codes, and it is taken off by itself when you pay. A parent who studies on the same account counts too. It cannot be added to a voucher code: if you use a code, the bigger of the two discounts applies.`,
        }]
      : []),
    {
      q: "Which courses do the study plans cover?",
      a: "All three: the Digital SAT, the GRE and the GMAT each have their own Sprint, Prep and Mastery plan. One package covers the plan for the course you are studying, and the lessons, practice sets and mock exams it schedules stay free.",
    },
    {
      q: "Who pays for students under 18?",
      a: "A parent or guardian buys plans for students aged 13 to 17, from their family account.",
    },
    {
      q: "Can I get a refund?",
      a: "Yes, if no more than 20% of the package has been used. Write to support@examutor.com from the email on your account and say which package you bought. A package counts as more than 20% used once 20% of its access time has passed or 20% of what it includes has been used (study-plan days or AI tutor replies), and then it cannot be refunded. Access starts as soon as you pay, so at checkout you ask for it to start now, which ends the 14-day right to cancel. Packages never renew, so there is nothing to cancel later. Faulty content is always put right; the details are in our terms of service at examutor.com/legal/terms.",
    },
  ];

  return (
    <SitePage current="/packages">
      <section className="band-dark -mt-20 px-4 pb-10 pt-32 sm:px-6 md:pt-40">
        <div className="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-6">
          <div>
            <h1 className="font-display text-[3.4rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[6rem]">
              Packages
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-foreground">
              Start free. When you want a coach, pick a plan by how long you have until your test. One
              payment, never a subscription. Not ready? <a href="/#look-inside" className="font-medium text-heading underline underline-offset-4">Try a question first</a>.
            </p>
          </div>
          <p className="eyebrow rounded-full border-2 border-hairline px-4 py-2 text-muted-foreground">Prices in USD</p>
        </div>
      </section>

      <section className="band-dark px-4 pb-16 sm:px-6" aria-label="Packages">
        <div className="mx-auto max-w-6xl">
          <h2 className="sr-only">Free and study plan packages</h2>
          <PackageCards packages={packages} />
        </div>
      </section>

      <section id="code" className="band-dark scroll-mt-24 px-4 pb-16 sm:px-6" aria-labelledby="code-title">
        <div className="mx-auto max-w-6xl">
          <CodeBox packages={packages} />
        </div>
      </section>

      <section className="band-dark px-4 pb-20 sm:px-6" aria-labelledby="addons-title">
        <div className="mx-auto max-w-6xl">
          <h2 id="addons-title" className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em] md:text-5xl">
            Add-ons
          </h2>
          <p className="mt-3 max-w-2xl text-muted-foreground">
            The AI tutor answers follow-up questions in your own words. Add it for a month, or for the whole length of a plan.
          </p>
          <div className="mt-6">
            <AddOnRows packages={packages} />
          </div>
        </div>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="compare-title">
        <div className="mx-auto max-w-4xl">
          <p className="eyebrow text-center text-heading">Free or plan</p>
          <h2 id="compare-title" className="mt-5 text-center font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
            What you get
          </h2>
          <div className="mt-12 overflow-hidden rounded-[var(--radius-lg)] bg-[#141414] text-[#e9e5dc]">
            <table className="w-full text-start">
              <caption className="sr-only">What a free account and a study plan include</caption>
              <thead>
                <tr className="border-b border-[#34322f]">
                  <th scope="col" className="p-4 font-medium md:p-5">Included</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">Free</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">Plan</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.label} className="border-b border-[#34322f] last:border-0">
                    <th scope="row" className="p-4 font-normal md:p-5">{r.label}</th>
                    <td className="p-4 text-center md:p-5"><Mark on={r.free} /></td>
                    <td className="p-4 text-center md:p-5"><Mark on={r.plan} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="band-dark px-4 py-20 sm:px-6 md:py-28" aria-labelledby="pk-faq-title">
        <JsonLd data={faqJsonLd(faqs)} />
        <div className="mx-auto max-w-4xl">
          <h2 id="pk-faq-title" className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
            Questions
          </h2>
          <div className="mt-8 divide-y divide-hairline rounded-[var(--radius-lg)] bg-card px-5 md:px-7">
            {faqs.map((f) => (
              <details key={f.q} className="group py-1 [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 font-medium text-heading">
                  {f.q}
                  <span aria-hidden className="grid size-8 shrink-0 place-items-center rounded-full bg-muted transition-transform group-open:rotate-45">
                    <Plus className="size-4" />
                  </span>
                </summary>
                <p className="pb-5 pe-10 leading-relaxed text-foreground">{f.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>
      <ClosingCta title="Not sure which plan? Start with the free check" />
    </SitePage>
  );
}

function Mark({ on }: { on: boolean }) {
  return on ? (
    <Check aria-label="Yes" className="mx-auto size-5 text-primary" strokeWidth={2.5} />
  ) : (
    <Minus aria-label="No" className="mx-auto size-5 text-[#aaa59b]" />
  );
}
