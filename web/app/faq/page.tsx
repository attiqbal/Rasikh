import type { Metadata } from "next";
import { ChevronDown } from "lucide-react";
import { ClosingCta, PageHero, SectionTitle, SitePage } from "@/components/marketing";
import { JsonLd } from "@/components/json-ld";
import { faqs } from "@/lib/faqs";

export const metadata: Metadata = {
  title: "Questions answered",
  description: "What Examutor is, what is free, how study plans are paid for, how parents follow progress, and how it relates to the official SAT.",
  alternates: { canonical: "/faq" },
};

// Plain questions and short answers, written so people, search engines and AI agents can all quote them.
export default function Faq() {
  return (
    <SitePage current="/faq">
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "FAQPage",
          mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
        }}
      />
      <PageHero eyebrow="You ask, we answer" title={<>Good to <span className="text-pulse">know</span></>}>
        <p>The short answers to what people ask before they start.</p>
      </PageHero>
      <section className="band-orange px-4 py-20 sm:px-6 md:py-28" aria-labelledby="faq-title">
        <div className="mx-auto max-w-3xl">
          <SectionTitle id="faq-title" eyebrow="Questions">
            Everything in one place
          </SectionTitle>
          <div className="mt-10 grid gap-3">
            {faqs.map((f, i) => (
              <details key={f.q} open={i === 0} className="group [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 rounded-full bg-[#141414] px-6 font-medium text-[#fdf9f0]">
                  <h2 className="text-base font-medium">{f.q}</h2>
                  <ChevronDown aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-180" strokeWidth={2} />
                </summary>
                <p className="mt-2 rounded-[28px] bg-card p-6 text-heading">{f.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
