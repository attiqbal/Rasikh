import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { SitePage } from "@/components/marketing";
import { legalDoc, legalDocs, legalHref, type Block, type Span } from "@/lib/legal";
import { pageMeta } from "@/lib/site";
import { getLocale, getT } from "@/lib/i18n-server";
import { richT } from "@/components/rich-t";

// One page per public legal document, generated from docs/legal (scripts/build-legal.mjs).
// Sign-up, the child invite and the footer link here.

export const dynamicParams = false;
export const generateStaticParams = () => legalDocs.map((d) => ({ slug: d.slug }));

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const doc = legalDoc((await params).slug);
  return doc ? pageMeta(legalHref(doc.slug), doc.title, doc.summary) : {};
}

function Inline({ spans }: { spans: Span[] }) {
  return (
    <>
      {spans.map((s, i) =>
        s.href ? (
          <a key={i} href={s.href} className="font-medium text-primary underline underline-offset-4">{s.text}</a>
        ) : s.b ? (
          <strong key={i} className="font-semibold text-heading">{s.text}</strong>
        ) : (
          <span key={i}>{s.text}</span>
        ),
      )}
    </>
  );
}

const anchor = (text: string) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

function BlockView({ block }: { block: Block }) {
  switch (block.t) {
    case "h2":
      return <h2 id={anchor(block.text)} className="mt-6 scroll-mt-24 font-display text-2xl uppercase leading-[0.95] text-heading md:text-3xl">{block.text}</h2>;
    case "p":
      return <p><Inline spans={block.inl} /></p>;
    case "ul":
    case "ol": {
      const List = block.t;
      return (
        <List className={`flex flex-col gap-2 ps-5 ${block.t === "ol" ? "list-decimal" : "list-disc"} marker:text-primary`}>
          {block.items.map((item, i) => <li key={i}><Inline spans={item} /></li>)}
        </List>
      );
    }
    case "table":
      // Wide tables scroll inside their own box on a phone; the page itself never scrolls sideways.
      return (
        <div className="overflow-x-auto rounded-[var(--radius-md)] border border-hairline" tabIndex={0} role="region" aria-label="Table">
          <table className="w-full min-w-[36rem] border-collapse text-start text-sm">
            <thead>
              <tr className="bg-card">
                {block.head.map((h, i) => <th key={i} scope="col" className="px-3 py-2 font-semibold text-heading"><Inline spans={h} /></th>)}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r} className="border-t border-hairline align-top">
                  {row.map((c, i) => <td key={i} className="px-3 py-2"><Inline spans={c} /></td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
  }
}

export default async function LegalPage({ params }: { params: Promise<{ slug: string }> }) {
  const t = await getT();
  const locale = await getLocale();
  const doc = legalDoc((await params).slug);
  if (!doc) notFound();
  const sections = doc.blocks.filter((b): b is Extract<Block, { t: "h2" }> => b.t === "h2");
  return (
    <SitePage current="/legal">
      <article className="mx-auto max-w-3xl px-4 pb-20 pt-10 sm:px-6 md:pt-14">
        <p className="eyebrow text-primary"><a href="/legal" className="underline-offset-4 hover:underline">{t("site.footer.legal")}</a></p>
        <h1 className="mt-4 break-words font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em] text-heading md:text-6xl">{doc.title}</h1>
        <p className="mt-4 text-muted-foreground">{doc.summary}</p>
        {locale !== "en" && <p className="mt-3 text-sm text-muted-foreground">{t("legal.englishOnly")}</p>}
        {sections.length > 3 && (
          <nav aria-label={t("legal.onPage")} className="mt-8 rounded-[var(--radius-md)] bg-card p-4 text-sm">
            <p className="eyebrow text-heading">{t("legal.onPage")}</p>
            <ol className="mt-2 grid gap-x-6 sm:grid-cols-2">
              {sections.map((s) => (
                <li key={s.text}>
                  <a href={`#${anchor(s.text)}`} className="inline-flex min-h-9 items-center text-muted-foreground hover:text-heading">{s.text}</a>
                </li>
              ))}
            </ol>
          </nav>
        )}
        <div className="mt-8 flex flex-col gap-4 leading-relaxed text-foreground">
          {doc.blocks.map((b, i) => <BlockView key={i} block={b} />)}
        </div>
        <nav aria-label={t("legal.others")} className="mt-14 border-t border-hairline pt-6">
          <p className="eyebrow text-heading">{t("legal.othersShort")}</p>
          <ul className="mt-2 grid gap-x-6 sm:grid-cols-2">
            {legalDocs.filter((d) => d.slug !== doc.slug).map((d) => (
              <li key={d.slug}>
                <a href={legalHref(d.slug)} className="inline-flex min-h-11 items-center font-medium text-primary underline underline-offset-4">{d.title}</a>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm text-muted-foreground">
            {richT(t("legal.aboutThis"), {
              email: <a href="mailto:support@examutor.com" dir="ltr" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>,
            })}
          </p>
        </nav>
      </article>
    </SitePage>
  );
}
