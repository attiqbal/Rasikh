import type { ReactNode } from "react";
import { ArrowRight, GraduationCap, Info, Package, Route, Sparkles } from "lucide-react";
import { Logo } from "@/components/logo";
import { HeaderAccount, SchoolHeaderAccount, TabBarAccount } from "@/components/returning-visitor";
import { LanguageToggle } from "@/components/ui";
import { courseHref, liveExams } from "@/lib/catalogue";
import { OPERATOR } from "@/lib/site";
import { getT } from "@/lib/i18n-server";

// Shared chrome for the signed-out site. The school site (home, help, contact, legal) has a small
// header and footer of its own; exam preparation keeps the floating pill header with its menu, the sitemap
// footer, the phone call-to-action bar and the poster type pieces. See docs/product/SITEMAP.md.

// label and short are message keys under "site".
export const SITE_MENU = [
  { href: "/courses", label: "courses", short: "courses", icon: GraduationCap },
  { href: "/exam-prep#look-inside", label: "tryFree", short: "tryFree", icon: Sparkles },
  { href: "/packages", label: "packages", short: "packages", icon: Package },
  { href: "/how-it-works", label: "howItWorks", short: "how", icon: Route },
  { href: "/about", label: "about", short: "about", icon: Info },
] as const;

/**
 * The floating pill header. Like Mock Test Room's: the logo is Home, the menu leads with
 * Courses, then the free try-out and Packages, with Sign in and the main action on the right. Phones keep every link visible in a bottom tab bar instead of a hidden menu.
 */
export async function SiteHeader({ current }: { current?: string }) {
  const t = await getT();
  return (
    <header className="sticky top-3 z-30 px-3">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 rounded-full bg-[#232323] ps-2 pe-2 text-[#fdf9f0]">
        <a href="/" aria-label={t("site.home", { site: t("common.brandBoth") })} className="rounded-full pe-2">
          <Logo />
        </a>
        <nav aria-label={t("site.mainNav")} className="hidden items-center gap-1 text-sm font-medium lg:flex">
          {SITE_MENU.map((m) => (
            <a
              key={m.href}
              href={m.href}
              aria-current={current === m.href ? "page" : undefined}
              className={`rounded-full px-3.5 py-2 ${current === m.href ? "bg-[#333] text-heading" : "hover:bg-[#333]"}`}
            >
              {t(`site.${m.label}`)}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-1 text-sm font-medium">
          <HeaderAccount />
        </div>
      </div>
    </header>
  );
}

/** Phones and tablets: every menu link stays visible in the thumb zone, the main action last. */
export async function SiteTabBar({ current }: { current?: string }) {
  const t = await getT();
  const items = SITE_MENU.filter((m) => m.href !== "/about");
  return (
    <nav aria-label={t("site.siteNav")} className="pb-safe fixed inset-x-0 bottom-0 z-40 border-t border-hairline bg-[#141414]/95 px-2 pt-1.5 backdrop-blur lg:hidden">
      <ul className="mx-auto grid max-w-lg grid-cols-5">
        {items.map(({ href, short, icon: Icon }) => (
          <li key={href}>
            <a
              href={href}
              aria-current={current === href ? "page" : undefined}
              className={`flex min-h-14 flex-col items-center justify-center gap-1 rounded-2xl text-[11px] font-medium ${current === href ? "text-primary" : "text-[#cfcac0]"}`}
            >
              <Icon aria-hidden className="size-5" />
              {t(`site.${short}`)}
            </a>
          </li>
        ))}
        <li>
          <TabBarAccount />
        </li>
      </ul>
    </nav>
  );
}

// One link per destination: no page appears twice.
// Titles and labels are message keys under "site.footer"; course names stay as they are.
const FOOTER: { title: string; links: { href: string; label: string; raw?: boolean }[] }[] = [
  {
    title: "courses",
    links: [
      { href: "/courses", label: "allCourses" },
      ...liveExams.map((e) => ({ href: courseHref(e.id), label: e.name, raw: true })),
    ],
  },
  {
    title: "free",
    links: [
      { href: "/exam-prep#look-inside", label: "tryQuestion" },
      { href: "/sign-up", label: "startFree" },
      { href: "/tools/financial-calculator", label: "finCalc" },
    ],
  },
  {
    title: "account",
    links: [
      { href: "/packages", label: "packagesPrices" },
      { href: "/packages#code", label: "voucher" },
      { href: "/sign-in", label: "signIn" },
    ],
  },
  {
    title: "brand",
    links: [
      { href: "/how-it-works", label: "howItWorks" },
      { href: "/how-it-works#faq", label: "faq" },
      { href: "/blog", label: "guides" },
      { href: "/why-examutor", label: "why" },
      { href: "/about", label: "aboutUs" },
      { href: "/contact", label: "contact" },
    ],
  },
  {
    title: "legal",
    links: [
      { href: "/legal/terms", label: "terms" },
      { href: "/legal/privacy", label: "privacy" },
      { href: "/legal/cookies", label: "cookies" },
      { href: "/legal", label: "allLegal" },
    ],
  },
];

/** Sitemap footer with the giant wordmark and the small print in mono, as on Mock Test Room. */
export async function SiteFooter() {
  const t = await getT();
  const ft = (k: string) => t(`site.footer.${k}`, { site: t("common.brand") });
  return (
    <footer className="band-dark border-t border-hairline px-4 pb-32 pt-14 text-sm text-muted-foreground lg:pb-12">
      <div className="mx-auto max-w-6xl sm:px-2 lg:px-4">
        <div className="grid gap-10 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-[1.2fr_repeat(5,1fr)]">
          <div className="text-heading">
            <a href="/" aria-label={t("site.home", { site: t("common.brandBoth") })} className="inline-block">
              <Logo />
            </a>
            <p className="mt-3 text-muted-foreground">{t("site.tagline")}</p>
          </div>
          {FOOTER.map((col) => (
            <nav key={col.title} aria-label={ft(col.title)}>
              <p className="eyebrow text-heading">{ft(col.title)}</p>
              <ul className="mt-3 flex flex-col">
                {col.links.map((l) => (
                  <li key={l.href + l.label}>
                    <a href={l.href} className="inline-flex min-h-10 items-center hover:text-heading">
                      {l.raw ? l.label : ft(l.label)}
                    </a>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
        <hr className="mt-12 border-hairline" />
        <p
          aria-hidden
          className="mt-8 select-none font-display text-[min(14.5vw,11.5rem)] uppercase leading-[0.8] tracking-[-0.05em] text-heading"
        >
          {t("common.brand")}
        </p>
        <div className="mt-8 max-w-3xl space-y-2 font-mono text-xs leading-relaxed">
          <p>{t("site.operator", { site: t("common.brand"), name: OPERATOR.name, number: OPERATOR.number })}</p>
          <p>{t("site.original")} {t("site.disclaimer", { site: t("common.brand") })}</p>
        </div>
      </div>
    </footer>
  );
}

/** The school site's header: the name, the other language, Help and Sign in. Nothing to sell. */
export async function SchoolSiteHeader() {
  const t = await getT();
  return (
    <header className="sticky top-3 z-30 px-3">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 rounded-full bg-[#232323] px-2 text-[#fdf9f0]">
        <a href="/" aria-label={t("site.home", { site: t("common.brandBoth") })} className="rounded-full pe-2">
          <Logo wordmark="sm" />
        </a>
        <nav aria-label={t("site.mainNav")} className="flex items-center gap-1 text-sm font-medium">
          <a href="/help" className="inline-flex min-h-10 items-center rounded-full px-3 hover:bg-[#333]">{t("schoolSite.help")}</a>
          <LanguageToggle />
          <SchoolHeaderAccount />
        </nav>
      </div>
    </header>
  );
}

const SCHOOL_LINKS = [
  { href: "/help", label: "schoolSite.help" },
  { href: "/contact", label: "site.footer.contact" },
  { href: "/legal/privacy", label: "site.footer.privacy" },
  { href: "/legal/terms", label: "site.footer.terms" },
  { href: "/legal", label: "site.footer.allLegal" },
  { href: "/exam-prep", label: "schoolSite.examPrep" },
];

export async function SchoolSiteFooter() {
  const t = await getT();
  return (
    <footer className="band-dark border-t border-hairline px-4 py-14 text-sm text-muted-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-10 sm:px-2 lg:px-4">
        <div className="flex flex-wrap items-start justify-between gap-8">
          <div className="text-heading">
            <Logo />
            <p className="mt-3 text-muted-foreground">{t("schoolSite.tagline")}</p>
          </div>
          <nav aria-label={t("site.siteNav")}>
            <ul className="grid gap-x-10 sm:grid-cols-2">
              {SCHOOL_LINKS.map((l) => (
                <li key={l.href}>
                  <a href={l.href} className="inline-flex min-h-10 items-center hover:text-heading">{t(l.label)}</a>
                </li>
              ))}
            </ul>
          </nav>
        </div>
        <p className="max-w-3xl font-mono text-xs leading-relaxed">
          {t("site.operator", { site: t("common.brand"), name: OPERATOR.name, number: OPERATOR.number })}
        </p>
      </div>
    </footer>
  );
}

/** Pages that belong to exam preparation keep its menu; every other page is the school site. */
const EXAM_PREP = /^\/(exam-prep|courses|packages|how-it-works|about|why-examutor|blog|tools)(\/|$)/;

/** Header, page body and footer for every signed-out page except the two front pages. */
export function SitePage({ current, children }: { current: string; children: ReactNode }) {
  if (!EXAM_PREP.test(current)) {
    return (
      <div className="relative overflow-x-clip">
        <SchoolSiteHeader />
        <main id="main">{children}</main>
        <SchoolSiteFooter />
      </div>
    );
  }
  return (
    <div className="relative overflow-x-clip">
      <SiteHeader current={current} />
      <main id="main">{children}</main>
      <SiteFooter />
      <SiteTabBar current={current} />
    </div>
  );
}

/** Dark poster hero used at the top of each signed-out page. */
export function PageHero({ eyebrow, title, children }: { eyebrow: string; title: ReactNode; children?: ReactNode }) {
  return (
    <section className="band-dark -mt-20 px-4 pb-16 pt-32 text-center sm:px-6 md:pb-24 md:pt-40">
      <p className="eyebrow inline-flex items-center gap-2 rounded-full border-2 border-primary px-4 py-2 text-heading">{eyebrow}</p>
      <h1 className="mx-auto mt-8 max-w-5xl font-display text-[2.9rem] uppercase leading-[0.85] tracking-[-0.04em] sm:text-[5rem] lg:text-[6.5rem]">
        {title}
      </h1>
      {children && <div className="mx-auto mt-8 max-w-[38rem] text-base leading-relaxed text-foreground md:text-lg">{children}</div>}
    </section>
  );
}

export function SectionTitle({ id, eyebrow, children }: { id: string; eyebrow: string; children: ReactNode }) {
  return (
    <div className="text-center">
      <p className="eyebrow text-heading">{eyebrow}</p>
      <h2 id={id} className="mx-auto mt-5 max-w-4xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-[6.75rem]">
        {children}
      </h2>
    </div>
  );
}

export function PrimaryButton({ href, children, full = false }: { href: string; children: ReactNode; full?: boolean }) {
  return (
    <a
      href={href}
      className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-full bg-primary px-6 font-medium text-primary-foreground transition hover:brightness-105 active:scale-[0.98] ${
        full ? "w-full" : ""
      }`}
    >
      {children} <ArrowRight aria-hidden className="size-5" />
    </a>
  );
}

export function SecondaryButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex min-h-12 items-center justify-center rounded-full border-2 border-primary px-6 font-medium text-heading transition hover:bg-primary hover:text-primary-foreground active:scale-[0.98]"
    >
      {children}
    </a>
  );
}

/** Closing call to action shared by the signed-out pages. */
export async function ClosingCta({ title }: { title?: string }) {
  const t = await getT();
  return (
    <section className="band-dark border-t border-hairline px-4 py-20 text-center sm:px-6 md:py-28">
      <h2 className="mx-auto max-w-4xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">{title ?? t("site.cta.title")}</h2>
      <p className="mx-auto mt-6 max-w-xl text-foreground">{t("site.cta.body")}</p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <PrimaryButton href="/sign-up">{t("site.footer.startFree")}</PrimaryButton>
        <SecondaryButton href="/exam-prep#look-inside">{t("site.cta.look")}</SecondaryButton>
      </div>
    </section>
  );
}
