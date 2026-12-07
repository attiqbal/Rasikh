import { ArrowRight } from "lucide-react";
import { accessLineT, cardBullets, price, type SitePackage } from "@/lib/packages";
import { getT } from "@/lib/i18n-server";
import type { T } from "@/lib/i18n";

// Package cards and add-on rows for the Packages page and the landing page, laid out like Mock
// Test Room's: an eyebrow label, the name, a big price, one line on access, the features as
// chips and one button at the bottom. Colours are Examutor's own (Poster palette).

export async function PackageCards({ packages, cta = "sign-up" }: { packages: SitePackage[]; cta?: "sign-up" | "app" }) {
  const t = await getT();
  const cards = packages.filter((p) => p.kind !== "addon");
  return (
    <div className={`grid gap-4 sm:grid-cols-2 ${cards.length >= 4 ? "lg:grid-cols-4" : "lg:grid-cols-3"}`}>
      {cards.map((p) => (
        <PackageCard key={p.id} t={t} pkg={p} href={cta === "app" ? "/app/packages" : p.kind === "free" ? "/sign-up" : `/sign-up?package=${p.id}`} />
      ))}
    </div>
  );
}

function PackageCard({ pkg, href, t }: { pkg: SitePackage; href: string; t: T }) {
  const hi = pkg.highlight;
  return (
    <article
      className={`flex flex-col rounded-[var(--radius-lg)] p-6 ${hi ? "band-lilac ring-4 ring-primary" : "bg-card text-card-foreground"}`}
      aria-labelledby={`pkg-${pkg.id}`}
    >
      {pkg.label ? (
        <span dir="auto" className={`eyebrow w-fit ${hi ? "rounded-full bg-[#141414] px-3 py-1.5 text-primary" : "text-muted-foreground"}`}>{pkg.label}</span>
      ) : (
        <span className="eyebrow text-muted-foreground">{pkg.kind === "free" ? t("pkgs.card.tryIt") : t("pkgs.card.plan")}</span>
      )}
      <h3 id={`pkg-${pkg.id}`} className="mt-3 text-xl font-semibold text-heading">
        {pkg.name}
      </h3>
      <p className="mt-2 flex items-start gap-1 font-display text-heading">
        {pkg.price_cents === 0 ? (
          <span className="text-6xl leading-[0.85]">{t("pkgs.card.free")}</span>
        ) : (
          <>
            <span className="mt-1 text-base">{t("pkgs.card.usd")}</span>
            <span className="text-6xl leading-[0.85]">{price(pkg.price_cents)}</span>
          </>
        )}
      </p>
      <p className="mt-3 text-sm text-muted-foreground">
        {/* The summary and bullets are admin-written content, often English: each keeps its own direction. */}
        {pkg.summary && <span dir="auto" className="block">{pkg.summary}.</span>}
        {accessLineT(pkg, t)}
      </p>
      <ul className="mt-5 flex flex-1 flex-col items-start gap-2">
        {cardBullets(pkg).map((b) => (
          <li key={b} dir="auto" className={`rounded-2xl px-3 py-1.5 text-sm ${hi ? "bg-[#141414]/10 text-heading" : "bg-muted text-foreground"}`}>
            {b}
          </li>
        ))}
      </ul>
      <a
        href={href}
        className={`mt-6 inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-5 font-semibold transition active:scale-[0.98] ${
          hi ? "bg-[#141414] text-[#fdf9f0]" : "bg-primary text-primary-foreground hover:brightness-105"
        }`}
      >
        {pkg.kind === "free" ? t("site.footer.startFree") : t("pkgs.card.choose", { name: pkg.name })} <ArrowRight aria-hidden className="size-4" />
      </a>
    </article>
  );
}

/** Add-ons ("top-ups" on Mock Test Room): one row each, name, what it is, price. */
export async function AddOnRows({ packages }: { packages: SitePackage[] }) {
  const t = await getT();
  const addons = packages.filter((p) => p.kind === "addon");
  if (!addons.length) return null;
  return (
    <ul className="grid gap-3 md:grid-cols-2">
      {addons.map((a) => (
        <li key={a.id} className="flex items-center justify-between gap-4 rounded-[var(--radius-lg)] bg-card px-5 py-4">
          <span className="grid">
            <span className="font-medium text-heading">{a.name}</span>
            <span dir="auto" className="text-sm text-muted-foreground">
              {[a.summary, ...a.bullets].filter(Boolean).join(" · ")}
            </span>
          </span>
          <span className="shrink-0 font-display text-2xl text-heading">
            <span className="text-sm">{t("pkgs.card.usd")}</span>{" "}
            {price(a.price_cents)}
          </span>
        </li>
      ))}
    </ul>
  );
}
