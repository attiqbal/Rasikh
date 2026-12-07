import type { Metadata } from "next";
import { faqJsonLd, pageMeta } from "@/lib/site";
import { JsonLd } from "@/components/json-ld";
import { Check, Minus, Plus } from "lucide-react";
import { AddOnRows, PackageCards } from "@/components/packages";
import { CodeBox } from "@/components/code-box";
import { ClosingCta, SitePage } from "@/components/marketing";
import { loadOffer, usd } from "@/lib/packages";
import { getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";
import { SITE_NAME } from "@/lib/site";

export const metadata: Metadata = pageMeta("/packages", "Packages and prices", "Start free. Sprint, Prep and Mastery study plans are one payment, never a subscription. Add the AI tutor or use a voucher code.");

// Prices come from the server (Admin edits them); one-time passes, no founding offer, voucher
// codes for gifts and scholarships (docs/product/PRICING.md, approved by Atif 2026-11-05).

// What a free account has and what a plan adds. Only lists what the app does today.
// label is a message key under pkgs.row.
const rows: { label: string; free: boolean; plan: boolean }[] = [
  { label: "practice", free: true, plan: true },
  { label: "lessons", free: true, plan: true },
  { label: "mocks", free: true, plan: true },
  { label: "map", free: true, plan: true },
  { label: "traps", free: true, plan: true },
  { label: "schedule", free: false, plan: true },
  { label: "placed", free: false, plan: true },
  { label: "catchup", free: false, plan: true },
];

export default async function Packages() {
  const { packages, siblingsPercent } = await loadOffer();
  const plans = packages.filter((p) => p.kind === "plan");
  const cheapest = plans.length ? Math.min(...plans.map((p) => p.price_cents)) : 0;
  const t = await getT();
  const f = (k: string, v: Record<string, string | number> = {}) => ({ q: t(`pkgs.faq.${k}.q`), a: t(`pkgs.faq.${k}.a`, { site: SITE_NAME, ...v }) });
  const faqs = [
    f("sub"),
    f("free"),
    f("codes"),
    f("pay", { price: usd(cheapest) }),
    // Only shown while the owner has the siblings discount switched on in Admin.
    ...(siblingsPercent > 0 ? [f("siblings", { percent: siblingsPercent })] : []),
    f("courses"),
    f("under18"),
    f("refund", { email: "support@examutor.com", terms: "examutor.com/legal/terms" }),
  ];

  return (
    <SitePage current="/packages">
      <section className="band-dark -mt-20 px-4 pb-10 pt-32 sm:px-6 md:pt-40">
        <div className="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-6">
          <div>
            <h1 className="font-display text-[3.4rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[6rem]">
              {t("site.packages")}
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-foreground">
              {richT(t("pkgs.page.intro"), {
                try: <a href="/#look-inside" className="font-medium text-heading underline underline-offset-4">{t("pkgs.page.tryFirst")}</a>,
              })}
            </p>
          </div>
          <p className="eyebrow rounded-full border-2 border-hairline px-4 py-2 text-muted-foreground">{t("pkgs.page.usd")}</p>
        </div>
      </section>

      <section className="band-dark px-4 pb-16 sm:px-6" aria-label={t("site.packages")}>
        <div className="mx-auto max-w-6xl">
          <h2 className="sr-only">{t("pkgs.page.cardsTitle")}</h2>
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
            {t("admin.pk.addons")}
          </h2>
          <p className="mt-3 max-w-2xl text-muted-foreground">
            {t("pkgs.page.addonsBody")}
          </p>
          <div className="mt-6">
            <AddOnRows packages={packages} />
          </div>
        </div>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="compare-title">
        <div className="mx-auto max-w-4xl">
          <p className="eyebrow text-center text-heading">{t("pkgs.page.freeOrPlan")}</p>
          <h2 id="compare-title" className="mt-5 text-center font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">
            {t("pkgs.page.whatYouGet")}
          </h2>
          <div className="mt-12 overflow-hidden rounded-[var(--radius-lg)] bg-[#141414] text-[#e9e5dc]">
            <table className="w-full text-start">
              <caption className="sr-only">{t("pkgs.page.caption")}</caption>
              <thead>
                <tr className="border-b border-[#34322f]">
                  <th scope="col" className="p-4 font-medium md:p-5">{t("pkgs.page.included")}</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">{t("pkgs.card.free")}</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">{t("pkgs.page.plan")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.label} className="border-b border-[#34322f] last:border-0">
                    <th scope="row" className="p-4 font-normal md:p-5">{t(`pkgs.row.${r.label}`)}</th>
                    <td className="p-4 text-center md:p-5"><Mark on={r.free} yes={t("pkgs.page.yes")} no={t("pkgs.page.no")} /></td>
                    <td className="p-4 text-center md:p-5"><Mark on={r.plan} yes={t("pkgs.page.yes")} no={t("pkgs.page.no")} /></td>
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
            {t("pkgs.page.questions")}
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
      <ClosingCta title={t("pkgs.page.cta")} />
    </SitePage>
  );
}

function Mark({ on, yes, no }: { on: boolean; yes: string; no: string }) {
  return on ? (
    <Check aria-label={yes} className="mx-auto size-5 text-primary" strokeWidth={2.5} />
  ) : (
    <Minus aria-label={no} className="mx-auto size-5 text-[#aaa59b]" />
  );
}
