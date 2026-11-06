import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SessionProvider } from "@/lib/session";
import { AppHeader, AppMain, SectionNav, TabBar } from "@/components/app-nav";

// The signed-in app is private: keep it out of search results and AI indexes.
export const metadata: Metadata = { robots: { index: false, follow: false } };

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <AppHeader />
      <AppMain>
        <SectionNav />
        {children}
      </AppMain>
      <TabBar />
    </SessionProvider>
  );
}
