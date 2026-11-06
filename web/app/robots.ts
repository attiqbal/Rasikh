import type { MetadataRoute } from "next";
import { PRIVATE_PATHS, abs } from "@/lib/site";

// Public pages are open to every crawler, AI agents included; the app, API and email links are
// not. On the locked server Caddy answers 401 and sends X-Robots-Tag: noindex before this is
// ever read (docs/product/SEO.md, "At launch").
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: "*", allow: "/", disallow: PRIVATE_PATHS }],
    sitemap: abs("/sitemap.xml"),
  };
}
