import type { Metadata } from "next";
import { SitePage } from "@/components/marketing";
import { liveExams, courseHref } from "@/lib/catalogue";

export const metadata: Metadata = { title: "Page not found", robots: { index: false, follow: false } };

// Any address that matches no page. Says so plainly and offers the places people most often want.
export default function NotFound() {
  const links = [
    { href: "/", label: "Home" },
    { href: "/courses", label: "All courses" },
    ...liveExams.map((e) => ({ href: courseHref(e.id), label: e.name })),
    { href: "/packages", label: "Packages and prices" },
    { href: "/app", label: "Your account" },
  ];
  return (
    <SitePage current="">
      <div className="mx-auto max-w-2xl px-4 pb-24 pt-14 text-center sm:px-6 md:pt-20">
        <p className="eyebrow text-primary">Error 404</p>
        <h1 className="mt-4 font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] text-heading md:text-7xl">We can&apos;t find that page</h1>
        <p className="mt-6 text-foreground">
          The link may be old, or the address may have a typo. Nothing is wrong with your account or your progress.
        </p>
        <ul className="mt-8 flex flex-wrap justify-center gap-2">
          {links.map((l, i) => (
            <li key={l.href}>
              <a
                href={l.href}
                className={`inline-flex min-h-11 items-center rounded-full px-5 font-semibold ${i === 0 ? "bg-primary text-primary-foreground" : "border-2 border-hairline text-heading hover:border-primary"}`}
              >
                {l.label}
              </a>
            </li>
          ))}
        </ul>
        <p className="mt-8 text-sm text-muted-foreground">
          Still stuck? Write to{" "}
          <a href="mailto:support@examutor.com" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>.
        </p>
      </div>
    </SitePage>
  );
}
