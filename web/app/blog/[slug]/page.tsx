import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ClosingCta, PrimaryButton, SitePage } from "@/components/marketing";
import { JsonLd } from "@/components/json-ld";
import { BlockView, Inline } from "@/components/blog-view";
import { EXAM_LABEL, readMinutes } from "@/lib/blog";
import { POSTS, getPost, postHref, relatedPosts } from "@/lib/blog-data";
import { blogMeta, blogPostJsonLd, breadcrumbJsonLd } from "@/lib/site";
import { getLocale, getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";

// One page per post in lib/blog-posts/. Server-rendered text, one h1, a key-points box that
// answers the post up front, sources, related guides and the shared disclaimer.

export const dynamicParams = false;
export const generateStaticParams = () => POSTS.map((p) => ({ slug: p.slug }));

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const post = getPost((await params).slug);
  return post ? blogMeta(post) : {};
}

const fmt = (iso: string, locale: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString(locale === "en" ? "en-GB" : locale, { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

export default async function BlogPostPage({ params }: { params: Promise<{ slug: string }> }) {
  const post = getPost((await params).slug);
  if (!post) notFound();
  const related = relatedPosts(post);
  const t = await getT();
  const locale = await getLocale();
  return (
    <SitePage current="/blog">
      <JsonLd data={blogPostJsonLd(post)} />
      <JsonLd data={breadcrumbJsonLd([{ name: "Home", path: "/" }, { name: "Study guides", path: "/blog" }, { name: post.title, path: postHref(post.slug) }])} />
      <article className="mx-auto max-w-3xl px-4 pb-20 pt-10 sm:px-6 md:pt-14">
        <nav aria-label={t("blog.crumb")} className="text-sm text-muted-foreground">
          <a href="/blog" className="underline underline-offset-4 hover:text-heading">{t("site.footer.guides")}</a> <span aria-hidden>/</span> {EXAM_LABEL[post.exam]}
        </nav>
        <h1 className="mt-4 font-display text-4xl leading-[0.95] text-heading md:text-6xl">{post.title}</h1>
        <p className="mt-4 text-sm text-muted-foreground">
          {t("blog.by", { site: t("common.brand") })} · {richT(t("blog.updated"), { date: <time dateTime={post.updated}>{fmt(post.updated, locale)}</time> })} · {t("blog.minRead", { n: readMinutes(post) })} · {t("blog.for", { who: post.audience })}
        </p>

        <aside aria-labelledby="key-points" className="mt-8 rounded-[var(--radius-lg)] bg-card p-6">
          <h2 id="key-points" className="eyebrow text-heading">{t("blog.short")}</h2>
          <ul className="mt-3 flex list-disc flex-col gap-2 ps-5 marker:text-primary">
            {post.keyPoints.map((k) => <li key={k}><Inline text={k} /></li>)}
          </ul>
        </aside>

        <div className="mt-8 flex flex-col gap-5 text-lg leading-relaxed text-foreground">
          {post.blocks.map((b, i) => <BlockView key={i} block={b} />)}
        </div>

        {post.sources.length > 0 && (
          <section aria-labelledby="sources" className="mt-12">
            <h2 id="sources" className="eyebrow text-heading">{t("blog.sources")}</h2>
            <ul className="mt-3 flex list-disc flex-col gap-1 ps-5 text-sm marker:text-primary">
              {post.sources.map((s) => (
                <li key={s.url}><a href={s.url} rel="noopener" className="text-primary underline underline-offset-4">{s.label}</a></li>
              ))}
            </ul>
          </section>
        )}

        {related.length > 0 && (
          <section aria-labelledby="related" className="mt-12">
            <h2 id="related" className="eyebrow text-heading">{t("blog.keep")}</h2>
            <ul className="mt-3 grid gap-3">
              {related.map((r) => (
                <li key={r.slug}><a href={postHref(r.slug)} className="font-medium text-primary underline underline-offset-4">{r.title}</a></li>
              ))}
            </ul>
          </section>
        )}

        <div className="mt-12 rounded-[var(--radius-lg)] border-2 border-primary p-6 text-center">
          <p className="font-display text-2xl text-heading">{t("blog.practise")}</p>
          <p className="mt-2 text-sm text-muted-foreground">{t("blog.freeStart")}</p>
          <div className="mt-5 flex justify-center"><PrimaryButton href={post.cta.href}>{post.cta.label}</PrimaryButton></div>
        </div>

        <p className="mt-10 text-xs leading-relaxed text-muted-foreground">{t("site.disclaimer", { site: t("common.brand") })}</p>
      </article>
      <ClosingCta />
    </SitePage>
  );
}
