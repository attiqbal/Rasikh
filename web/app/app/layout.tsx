import type { ReactNode } from "react";
import { SessionProvider } from "@/lib/session";
import { AppHeader, SectionNav, TabBar } from "@/components/app-nav";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <AppHeader />
      <div className="mx-auto min-h-dvh max-w-3xl px-4 pb-28 pt-4 sm:px-6 md:pb-16">
        <SectionNav />
        {children}
      </div>
      <TabBar />
    </SessionProvider>
  );
}
