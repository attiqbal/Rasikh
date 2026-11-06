import type { MetadataRoute } from "next";
import { PUBLIC_PAGES, abs } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return PUBLIC_PAGES.map((p) => ({ url: abs(p.path), changeFrequency: "weekly", priority: p.priority }));
}
