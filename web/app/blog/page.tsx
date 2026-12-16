import type { Metadata } from "next";
import { ClosingCta, PageHero, SitePage } from "@/components/marketing";
import { JsonLd } from "@/components/json-ld";
import { EXAM_LABEL, readMinutes, type BlogExam } from "@/lib/blog";
import { POSTS, postHref } from "@/lib/blog-data";
import { blogIndexJsonLd, breadcrumbJsonLd, pageMeta } from "@/lib/site";
import { getLocale, getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";

export const metadata: Metadata = {
  ...pageMeta("/blog", "Study guides for the SAT, GRE, GMAT and CFA", "Original guides to the Digital SAT, GRE, GMAT and CFA: formats, timing, scores, common mistakes and study plans. Plain language, no score promises."),
  alternates: { canonical: "/blog", types: { "application/rss+xml": "/blog/feed.xml" } },
};

const ORDER: BlogExam[] = ["sat", "gre", "gmat", "general", "parents", "cfa"];

const fmt = (iso: string, locale: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString(locale === "en" ? "en-GB" : locale, { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

export default async function Blog() {
  const t = await getT();
  const locale = await getLocale();
  return (
    <SitePage current="/blog">
      <JsonLd data={blogIndexJsonLd()} />
      <JsonLd data={breadcrumbJsonLd([{ name: "Home", path: "/" }, { name: "Study guides", path: "/blog" }])} />
      <PageHero eyebrow={t("site.footer.guides")} title={richT(t("blog.title"), { test: <span className="text-pulse">{t("blog.theTest")}</span> })}>
        <p>{t("blog.intro")}</p>
        {locale !== "en" && <p className="mt-3 text-sm">{t("blog.englishOnly")}</p>}
      </PageHero>
      <section className="band-dark px-4 pb-20 sm:px-6 md:pb-28" aria-label={t("blog.all")}>
        <div className="mx-auto max-w-5xl space-y-14">
          {ORDER.map((exam) => {
            const posts = POSTS.filter((p) => p.exam === exam);
            if (posts.length === 0) return null;
            return (
              <div key={exam}>
                <h2 className="eyebrow text-heading">{EXAM_LABEL[exam]}</h2>
                <ul className="mt-4 grid gap-4 md:grid-cols-2">
                  {posts.map((p) => (
                    <li key={p.slug} className="rounded-[var(--radius-lg)] bg-card p-6">
                      <h3 className="font-display text-2xl leading-[1] text-heading">
                        <a href={postHref(p.slug)} className="hover:text-primary">{p.title}</a>
                      </h3>
                      <p className="mt-3 leading-relaxed">{p.description}</p>
                      <p className="mt-4 text-xs text-muted-foreground">
                        {richT(t("blog.updated"), { date: <time dateTime={p.updated}>{fmt(p.updated, locale)}</time> })} · {t("blog.minRead", { n: readMinutes(p) })}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
      </section>
      <ClosingCta />
    </SitePage>
  );
}
