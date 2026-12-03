import type { Metadata } from "next";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, calculatorJsonLd, pageMeta } from "@/lib/site";
import { PageHero, SitePage } from "@/components/marketing";
import { FinancialCalculator } from "@/components/exam/financial-calculator";

export const metadata: Metadata = pageMeta(
  "/tools/financial-calculator",
  "Free financial calculator",
  "A free financial calculator for time value of money, cash flows, bonds, loans and statistics. Works on your phone and needs no sign-up.",
);

export default function Page() {
  return (
    <SitePage current="/tools/financial-calculator">
      <JsonLd data={calculatorJsonLd()} />
      <JsonLd data={breadcrumbJsonLd([{ name: "Home", path: "/" }, { name: "Free financial calculator", path: "/tools/financial-calculator" }])} />
      <PageHero eyebrow="Free tool" title="Financial calculator">
        Time value of money, NPV and IRR, bond prices and duration, loan schedules and statistics, with no sign-up.
        Examutor is not affiliated with any calculator maker or exam body.
      </PageHero>
      <div className="mx-auto max-w-3xl px-4 pb-16">
        <FinancialCalculator />
        <p className="mt-8 text-sm text-muted-foreground">
          Preparing for the first CFA exam? Read <a href="/blog/cfa-level-1-at-a-glance" className="font-medium text-primary underline underline-offset-4">CFA Level I at a glance</a>.
        </p>
      </div>
    </SitePage>
  );
}
