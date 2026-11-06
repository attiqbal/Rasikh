import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";

// Public pages are open to search engines and AI search agents (the named bots below); the signed-in
// app, the API and account pages are not.
const PRIVATE = ["/app/", "/api/", "/consent/", "/verify-email", "/reset-password"];
const AGENTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Google-Extended", "Applebot-Extended"];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: "*", allow: "/", disallow: PRIVATE },
      ...AGENTS.map((userAgent) => ({ userAgent, allow: "/", disallow: PRIVATE })),
    ],
    sitemap: `${SITE_URL}/sitemap.xml`,
    host: SITE_URL,
  };
}
