import type { Metadata } from "next";
import type { ReactNode } from "react";
import { NO_INDEX } from "@/lib/site";
import { SessionProvider } from "@/lib/session";
import { TutorDock } from "@/components/tutor-dock";
import { AppHeader, AppMain, TabBar } from "@/components/app-nav";
import { CourseProvider } from "@/components/course";
import { PreferencesProvider } from "@/components/ui/preferences";
import { CommandBar } from "@/components/command-bar";

// The signed-in app is private to each account: never indexed (robots.txt also disallows /app/).
export const metadata: Metadata = { title: "Your account", robots: NO_INDEX };

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <PreferencesProvider>
        <CourseProvider>
          <AppHeader />
          <AppMain>
            {children}
          </AppMain>
          <TabBar />
          <TutorDock />
          {/* Rasikh 2031 (B12): command bar on every signed-in screen (Cmd/Ctrl+K). */}
          <CommandBar />
        </CourseProvider>
      </PreferencesProvider>
    </SessionProvider>
  );
}
