import type { ReactNode } from "react";
import { SessionProvider } from "@/lib/session";
import { AppHeader, AppMain, SectionNav, TabBar } from "@/components/app-nav";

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
