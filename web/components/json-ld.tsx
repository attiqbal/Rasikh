import { jsonLdString } from "@/lib/site";

/** A schema.org block for search engines and AI agents. Server-rendered, so it is in the HTML. */
export function JsonLd({ data }: { data: Record<string, unknown> }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLdString(data) }} />;
}
