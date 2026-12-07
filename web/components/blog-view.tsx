import { spans, type BlogBlock } from "@/lib/blog";
import { getT } from "@/lib/i18n-server";

/** Inline text with [links](/path) and **bold**, as plain React nodes. */
export function Inline({ text }: { text: string }) {
  return (
    <>
      {spans(text).map((s, i) =>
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

export function BlockView({ block }: { block: BlogBlock }) {
  switch (block.t) {
    case "p":
      return <p><Inline text={block.text} /></p>;
    case "h2":
      return <h2 id={anchor(block.text)} className="mt-8 scroll-mt-24 font-display text-3xl leading-[0.95] text-heading md:text-4xl">{block.text}</h2>;
    case "h3":
      return <h3 className="mt-4 text-xl font-semibold text-heading">{block.text}</h3>;
    case "ul":
    case "ol": {
      const List = block.t;
      return (
        <List className={`flex flex-col gap-2 ps-5 ${block.t === "ol" ? "list-decimal" : "list-disc"} marker:text-primary`}>
          {block.items.map((item, i) => <li key={i}><Inline text={item} /></li>)}
        </List>
      );
    }
    case "note":
      return <p className="rounded-[var(--radius-md)] border border-hairline bg-card p-4 text-sm text-muted-foreground"><Inline text={block.text} /></p>;
    case "table":
      // Wide tables scroll inside their own box on a phone; the page itself never scrolls sideways.
      return (
        <div className="overflow-x-auto rounded-[var(--radius-md)] border border-hairline" tabIndex={0} role="region" aria-label="Table">
          <table className="w-full min-w-[32rem] border-collapse text-start text-sm">
            <thead>
              <tr className="bg-card">
                {block.head.map((h, i) => <th key={i} scope="col" className="px-3 py-2 font-semibold text-heading">{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r} className="border-t border-hairline align-top">
                  {row.map((c, i) => <td key={i} className="px-3 py-2"><Inline text={c} /></td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
  }
}

/** "Study guides" strip for a course page: internal links from the pages that sell to the pages that teach. */
export async function GuidesBand({ posts, title }: { posts: { slug: string; title: string; description: string }[]; title?: string }) {
  if (posts.length === 0) return null;
  const t = await getT();
  return (
    <section className="band-dark border-t border-hairline px-4 py-16 sm:px-6 md:py-20" aria-labelledby="guides-title">
      <div className="mx-auto max-w-5xl">
        <h2 id="guides-title" className="eyebrow text-heading">{title ?? t("site.footer.guides")}</h2>
        <ul className="mt-6 grid gap-4 md:grid-cols-2">
          {posts.slice(0, 4).map((p) => (
            <li key={p.slug} className="rounded-[var(--radius-lg)] bg-card p-5">
              <a href={`/blog/${p.slug}`} className="font-display text-xl leading-tight text-heading hover:text-primary">{p.title}</a>
              <p className="mt-2 text-sm leading-relaxed">{p.description}</p>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-sm"><a href="/blog" className="font-medium text-primary underline underline-offset-4">{t("blog.all")}</a></p>
      </div>
    </section>
  );
}
