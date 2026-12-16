import type { Metadata } from "next";
import { SitePage } from "@/components/marketing";
import { liveExams, courseHref } from "@/lib/catalogue";
import { getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";

export const metadata: Metadata = { title: "Page not found", robots: { index: false, follow: false } };

// Any address that matches no page. Says so plainly and offers the places people most often want.
export default async function NotFound() {
  const t = await getT();
  const links = [
    { href: "/", label: t("notFound.home") },
    { href: "/courses", label: t("notFound.courses") },
    ...liveExams.map((e) => ({ href: courseHref(e.id), label: e.name })),
    { href: "/packages", label: t("notFound.packages") },
    { href: "/sign-in", label: t("auth.signIn") },
  ];
  return (
    <SitePage current="">
      <div className="mx-auto max-w-2xl px-4 pb-24 pt-14 text-center sm:px-6 md:pt-20">
        <p className="eyebrow text-primary">{t("notFound.eyebrow")}</p>
        <h1 className="mt-4 font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em] text-heading md:text-7xl">{t("notFound.title")}</h1>
        <p className="mt-6 text-foreground">
          {t("notFound.body")}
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
          {richT(t("notFound.stuck"), {
            email: <a href="mailto:support@examutor.com" dir="ltr" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>,
          })}
        </p>
      </div>
    </SitePage>
  );
}
