import type { Metadata } from "next";
import { NO_INDEX } from "@/lib/site";
import { OfflineStudy } from "@/components/offline-study";

// What the installed app shows when a page cannot load because the device is offline. The
// service worker (public/sw.js) keeps a copy of this page only, and serves it at whatever
// address failed, so "Try again" reloads the page the student wanted.
export const metadata: Metadata = { title: "You are offline", robots: NO_INDEX };

export default function OfflinePage() {
  return <OfflineStudy />;
}
