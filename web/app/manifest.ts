import type { MetadataRoute } from "next";

// The installable app (PWA): what Android, Chrome and desktop browsers read when a student adds
// Examutor to their home screen. iPhones read the apple-* tags set in app/layout.tsx and
// app/apple-icon.png instead. Colours are the dark "Night shift" look (globals.css).
// Icons are drawn from the logo by scripts/make-icons.mjs. See docs/product/PWA.md.
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/app",
    name: "Examutor",
    short_name: "Examutor",
    description: "Online testing and tuition: practice tests, mock exams, lessons and a tutor.",
    // Opens straight into the signed-in app; anyone signed out is sent to sign in from there.
    start_url: "/app?source=pwa",
    scope: "/",
    display: "standalone",
    orientation: "any",
    background_color: "#141414",
    theme_color: "#141414",
    lang: "en",
    dir: "ltr",
    categories: ["education"],
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icons/maskable-192.png", sizes: "192x192", type: "image/png", purpose: "maskable" },
      { src: "/icons/maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    // Long-press the home-screen icon on Android: jump straight into a tab.
    shortcuts: [
      { name: "Learn", url: "/app/learn?source=pwa", icons: [{ src: "/icons/icon-192.png", sizes: "192x192" }] },
      { name: "Practice", url: "/app/practice?source=pwa", icons: [{ src: "/icons/icon-192.png", sizes: "192x192" }] },
      { name: "Mock exam", url: "/app/exam?source=pwa", icons: [{ src: "/icons/icon-192.png", sizes: "192x192" }] },
    ],
  };
}
