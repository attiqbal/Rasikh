import type { Metadata } from "next";
import { pageMeta } from "@/lib/site";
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
      <PageHero eyebrow="Free tool" title="Financial calculator">
        Time value of money, NPV and IRR, bond prices and duration, loan schedules and statistics, with no sign-up.
        Examutor is not affiliated with any calculator maker or exam body.
      </PageHero>
      <div className="mx-auto max-w-3xl px-4 pb-16">
        <FinancialCalculator />
      </div>
    </SitePage>
  );
}
