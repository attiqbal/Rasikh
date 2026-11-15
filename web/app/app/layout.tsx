import type { Metadata } from "next";
import type { ReactNode } from "react";
import { NO_INDEX } from "@/lib/site";
import { SessionProvider } from "@/lib/session";
import { TutorDock } from "@/components/tutor-dock";
import { AppHeader, AppMain, TabBar } from "@/components/app-nav";
import { CourseProvider } from "@/components/course";

// The signed-in app is private to each account: never indexed (robots.txt also disallows /app/).
export const metadata: Metadata = { title: "Your account", robots: NO_INDEX };

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <CourseProvider>
        <AppHeader />
        <AppMain>
          {children}
        </AppMain>
        <TabBar />
        <TutorDock />
      </CourseProvider>
    </SessionProvider>
  );
}
