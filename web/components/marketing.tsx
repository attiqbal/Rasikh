import type { ReactNode } from "react";
import { ArrowRight, Menu } from "lucide-react";

// Shared chrome for the signed-out site: the floating pill header with its menu, the sitemap
// footer, the phone call-to-action bar and the poster type pieces. See docs/product/SITEMAP.md.

export const SITE_MENU = [
  { href: "/courses", label: "Courses" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/plans", label: "Plans" },
  { href: "/about", label: "About" },
] as const;

export function SiteHeader({ current }: { current?: string }) {
  return (
    <header className="sticky top-3 z-30 px-3">
      <div className="mx-auto flex h-14 max-w-3xl items-center justify-between gap-2 rounded-full bg-[#232323] pl-2 pr-2 text-[#fdf9f0]">
        <a href="/" className="flex items-center gap-2 font-display text-lg">
          <span aria-hidden className="grid size-10 place-items-center rounded-[14px] bg-[var(--color-ember-orange)] text-[#141414]">
            e
          </span>
          examutor
        </a>
        <nav aria-label="Main" className="flex items-center gap-1 text-[13px] font-medium">
          {SITE_MENU.map((m) => (
            <a
              key={m.href}
              href={m.href}
              aria-current={current === m.href ? "page" : undefined}
              className={`hidden rounded-full px-3 py-2 md:inline-block ${current === m.href ? "bg-[#333] text-heading" : "hover:bg-[#333]"}`}
            >
              {m.label}
            </a>
          ))}
          <a href="/sign-in" className="inline-flex min-h-10 items-center rounded-full border-2 border-primary px-4">
            Log in
          </a>
          {/* Phones: the same links in a drop-down. <details> works without any script. */}
          <details className="group relative md:hidden [&_summary::-webkit-details-marker]:hidden">
            <summary
              aria-label="Menu"
              className="grid size-10 cursor-pointer list-none place-items-center rounded-full hover:bg-[#333]"
            >
              <Menu aria-hidden className="size-5" />
            </summary>
            <div className="absolute right-0 top-12 w-64 rounded-[var(--radius-lg)] bg-[#232323] p-2 shadow-none ring-2 ring-hairline">
              <ul className="flex flex-col">
                {[{ href: "/", label: "Home" }, ...SITE_MENU].map((m) => (
                  <li key={m.href}>
                    <a
                      href={m.href}
                      aria-current={current === m.href ? "page" : undefined}
                      className="flex min-h-12 items-center rounded-full px-4 text-base hover:bg-[#333] aria-[current=page]:text-primary"
                    >
                      {m.label}
                    </a>
                  </li>
                ))}
                <li className="mt-1">
                  <a href="/sign-up" className="flex min-h-12 items-center justify-center rounded-full bg-primary px-4 text-base text-primary-foreground">
                    Start free
                  </a>
                </li>
              </ul>
            </div>
          </details>
        </nav>
      </div>
    </header>
  );
}

const FOOTER: { title: string; links: { href: string; label: string }[] }[] = [
  {
    title: "Courses",
    links: [
      { href: "/courses", label: "All courses" },
      { href: "/courses/sat", label: "Digital SAT" },
      { href: "/courses/sat#skills", label: "Skills and lessons" },
      { href: "/courses/sat#format", label: "Test format" },
    ],
  },
  {
    title: "Examutor",
    links: [
      { href: "/how-it-works", label: "How it works" },
      { href: "/#look-inside", label: "Look inside" },
      { href: "/plans", label: "Study plans" },
      { href: "/about", label: "About us" },
      { href: "/#faq", label: "FAQ" },
    ],
  },
  {
    title: "Your account",
    links: [
      { href: "/sign-up?as=learner", label: "Start as a learner" },
      { href: "/sign-up?as=parent", label: "Start as a parent" },
      { href: "/sign-in", label: "Log in" },
      { href: "/reset-password", label: "Reset password" },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="band-dark border-t border-hairline px-4 py-12 pb-32 text-sm text-muted-foreground md:pb-12">
      <div className="mx-auto grid max-w-6xl gap-10 sm:px-2 md:grid-cols-[1.4fr_repeat(3,1fr)] lg:px-4">
        <div>
          <p className="font-display text-lg text-heading">examutor</p>
          <p className="mt-1">Online testing and tuition.</p>
          <p className="mt-4 max-w-sm">
            Examutor is not affiliated with or endorsed by the College Board. SAT is a trademark registered
            by the College Board. Mock results are Examutor simulations, not official scores.
          </p>
        </div>
        {FOOTER.map((col) => (
          <nav key={col.title} aria-label={col.title}>
            <p className="eyebrow text-heading">{col.title}</p>
            <ul className="mt-3 flex flex-col">
              {col.links.map((l) => (
                <li key={l.href}>
                  <a href={l.href} className="inline-flex min-h-10 items-center hover:text-heading">
                    {l.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </div>
    </footer>
  );
}

/** Phones only: the main action stays in the thumb zone while scrolling. */
export function MobileCtaBar() {
  return (
    <div className="pb-safe fixed inset-x-0 bottom-0 z-40 px-4 pt-3 md:hidden">
      <PrimaryButton href="/sign-up" full>
        Start free
      </PrimaryButton>
    </div>
  );
}

/** Header, page body and footer for every signed-out page except the landing page. */
export function SitePage({ current, children }: { current: string; children: ReactNode }) {
  return (
    <div className="relative overflow-x-clip">
      <SiteHeader current={current} />
      <main className="pb-24 md:pb-0">{children}</main>
      <SiteFooter />
      <MobileCtaBar />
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
