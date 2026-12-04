import type { MetadataRoute } from "next";
import { PUBLIC_PAGES, abs } from "@/lib/site";

// lastModified is set only where we know it (blog posts carry an "updated" date); the other pages
// leave it out rather than claim a date we do not track.
export default function sitemap(): MetadataRoute.Sitemap {
  return PUBLIC_PAGES.map((p) => ({
    url: abs(p.path),
    ...(p.lastModified ? { lastModified: p.lastModified } : {}),
    priority: p.priority,
  }));
}
