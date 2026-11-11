// Helpers for the installable app (components/pwa.tsx, docs/product/PWA.md).

/** Running from the home screen (Android, desktop) or as an iOS home-screen app. */
export function isStandalone(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia?.("(display-mode: standalone)").matches || (navigator as { standalone?: boolean }).standalone === true;
}

export type Platform = "ios" | "ios-inapp" | "android" | "desktop";

/** Which install steps to show. iPadOS reports itself as a Mac, so touch points tell them apart. */
export function platformOf(ua: string, touchPoints = 0): Platform {
  const ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && touchPoints > 1);
  if (ios) return /FBAN|FBAV|Instagram|Line\/|TikTok|Snapchat|GSA\//.test(ua) ? "ios-inapp" : "ios";
  if (/Android/.test(ua)) return "android";
  return "desktop";
}
