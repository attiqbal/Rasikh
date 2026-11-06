import type { Metadata } from "next";
import type { ReactNode } from "react";
import { NO_INDEX } from "@/lib/site";
import { SessionProvider } from "@/lib/session";
import { TutorDock } from "@/components/tutor-dock";
import { AppHeader, AppMain, SectionNav, TabBar } from "@/components/app-nav";

// The signed-in app is private to each account: never indexed (robots.txt also disallows /app/).
export const metadata: Metadata = { title: "Your account", robots: NO_INDEX };

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <AppHeader />
      <AppMain>
        <SectionNav />
        {children}
      </AppMain>
      <TabBar />
      <TutorDock />
    </SessionProvider>
  );
}
