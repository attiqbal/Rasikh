import { llmsTxt } from "@/lib/site";

// /llms.txt: a Markdown map of the public site for AI agents (llmstxt.org). Built at build time
// from the same catalogue as the pages.
export const dynamic = "force-static";

export function GET() {
  return new Response(llmsTxt(), { headers: { "Content-Type": "text/markdown; charset=utf-8" } });
}
