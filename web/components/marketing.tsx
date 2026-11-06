import type { ReactNode } from "react";
import { ArrowRight, GraduationCap, Info, Package, Route, Sparkles } from "lucide-react";
import { Logo } from "@/components/logo";

// Shared chrome for the signed-out site: the floating pill header with its menu, the sitemap
// footer, the phone call-to-action bar and the poster type pieces. See docs/product/SITEMAP.md.

export const SITE_MENU = [
  { href: "/courses/sat", label: "Digital SAT", short: "SAT", icon: GraduationCap },
  { href: "/#look-inside", label: "Try free", short: "Try free", icon: Sparkles },
  { href: "/packages", label: "Packages", short: "Packages", icon: Package },
  { href: "/how-it-works", label: "How it works", short: "How", icon: Route },
  { href: "/about", label: "About", short: "About", icon: Info },
] as const;

/**
 * The floating pill header. Like Mock Test Room's: the logo is Home, the menu leads with the
 * course, then the free try-out and Packages, with Sign in, Sign up and the main action on the
 * right. Phones keep every link visible in a bottom tab bar instead of a hidden menu.
 */
export function SiteHeader({ current }: { current?: string }) {
  return (
    <header className="sticky top-3 z-30 px-3">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 rounded-full bg-[#232323] pl-2 pr-2 text-[#fdf9f0]">
        <a href="/" aria-label="Examutor home" className="rounded-full pr-2">
          <Logo />
        </a>
        <nav aria-label="Main" className="hidden items-center gap-1 text-sm font-medium lg:flex">
          {SITE_MENU.map((m) => (
            <a
              key={m.href}
              href={m.href}
              aria-current={current === m.href ? "page" : undefined}
              className={`rounded-full px-3.5 py-2 ${current === m.href ? "bg-[#333] text-heading" : "hover:bg-[#333]"}`}
            >
              {m.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-1 text-sm font-medium">
          <a href="/sign-in" className="inline-flex min-h-10 items-center rounded-full px-3 hover:bg-[#333]">
            Sign in
          </a>
          <a href="/sign-up" className="hidden min-h-10 items-center rounded-full px-3 hover:bg-[#333] sm:inline-flex">
            Sign up
          </a>
          <a
            href="/sign-up"
            className="hidden min-h-10 items-center gap-1.5 rounded-full bg-primary px-4 text-primary-foreground hover:brightness-105 sm:inline-flex"
          >
            Start free <ArrowRight aria-hidden className="size-4" />
          </a>
        </div>
      </div>
    </header>
  );
}

/** Phones and tablets: every menu link stays visible in the thumb zone, the main action last. */
export function SiteTabBar({ current }: { current?: string }) {
  const items = SITE_MENU.filter((m) => m.href !== "/about");
  return (
    <nav aria-label="Site" className="pb-safe fixed inset-x-0 bottom-0 z-40 border-t border-hairline bg-[#141414]/95 px-2 pt-1.5 backdrop-blur lg:hidden">
      <ul className="mx-auto grid max-w-lg grid-cols-5">
        {items.map(({ href, short, icon: Icon }) => (
          <li key={href}>
            <a
              href={href}
              aria-current={current === href ? "page" : undefined}
              className={`flex min-h-14 flex-col items-center justify-center gap-1 rounded-2xl text-[11px] font-medium ${current === href ? "text-primary" : "text-[#cfcac0]"}`}
            >
              <Icon aria-hidden className="size-5" />
              {short}
            </a>
          </li>
        ))}
        <li>
          <a href="/sign-up" className="flex min-h-14 flex-col items-center justify-center gap-1 rounded-2xl bg-primary text-[11px] font-semibold text-primary-foreground">
            <ArrowRight aria-hidden className="size-5" />
            Start free
          </a>
        </li>
      </ul>
    </nav>
  );
}

const FOOTER: { title: string; links: { href: string; label: string }[] }[] = [
  {
    title: "Courses",
    links: [
      { href: "/courses/sat", label: "Digital SAT" },
      { href: "/courses/sat#skills", label: "Skills and lessons" },
      { href: "/courses/sat#format", label: "Test format" },
      { href: "/courses", label: "Coming next" },
    ],
  },
  {
    title: "Free",
    links: [
      { href: "/#look-inside", label: "Try a question" },
      { href: "/sign-up", label: "Starting check" },
      { href: "/courses/sat#skills", label: "Lessons and videos" },
    ],
  },
  {
    title: "Account",
    links: [
      { href: "/packages", label: "Packages and prices" },
      { href: "/packages#code", label: "Use a voucher code" },
      { href: "/sign-in", label: "Sign in" },
      { href: "/sign-up?as=learner", label: "Sign up as a learner" },
      { href: "/sign-up?as=parent", label: "Sign up as a parent" },
    ],
  },
  {
    title: "Examutor",
    links: [
      { href: "/how-it-works", label: "How it works" },
      { href: "/about", label: "About us" },
      { href: "/how-it-works#faq", label: "FAQ" },
      { href: "/reset-password", label: "Reset password" },
    ],
  },
];

/** Sitemap footer with the giant wordmark and the small print in mono, as on Mock Test Room. */
export function SiteFooter() {
  return (
    <footer className="band-dark border-t border-hairline px-4 pb-32 pt-14 text-sm text-muted-foreground lg:pb-12">
      <div className="mx-auto max-w-6xl sm:px-2 lg:px-4">
        <div className="grid gap-10 md:grid-cols-[1.2fr_repeat(4,1fr)]">
          <div className="text-heading">
            <a href="/" aria-label="Examutor home" className="inline-block">
              <Logo />
            </a>
            <p className="mt-3 text-muted-foreground">Online testing and tuition.</p>
          </div>
          {FOOTER.map((col) => (
            <nav key={col.title} aria-label={col.title}>
              <p className="eyebrow text-heading">{col.title}</p>
              <ul className="mt-3 flex flex-col">
                {col.links.map((l) => (
                  <li key={l.href + l.label}>
                    <a href={l.href} className="inline-flex min-h-10 items-center hover:text-heading">
                      {l.label}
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
          className="mt-8 select-none font-display text-[19vw] uppercase leading-[0.8] tracking-[-0.05em] text-heading lg:text-[11.5rem]"
        >
          Examutor
        </p>
        <div className="mt-8 max-w-3xl space-y-2 font-mono text-xs leading-relaxed">
          <p>Practice content is original. Mock results are Examutor simulations, not official scores.</p>
          <p>
            SAT is a trademark registered by the College Board, which is not affiliated with and does not
            endorse Examutor.
          </p>
        </div>
      </div>
    </footer>
  );
}

/** Header, page body and footer for every signed-out page except the landing page. */
export function SitePage({ current, children }: { current: string; children: ReactNode }) {
  return (
    <div className="relative overflow-x-clip">
      <SiteHeader current={current} />
      <main>{children}</main>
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
export function ClosingCta({ title = "Find out where you stand today" }: { title?: string }) {
  return (
    <section className="band-dark border-t border-hairline px-4 py-20 text-center sm:px-6 md:py-28">
      <h2 className="mx-auto max-w-4xl font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">{title}</h2>
      <p className="mx-auto mt-6 max-w-xl text-foreground">Free starting check. No card needed.</p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <PrimaryButton href="/sign-up">Start free</PrimaryButton>
        <SecondaryButton href="/#look-inside">Look inside first</SecondaryButton>
      </div>
    </section>
  );
}
