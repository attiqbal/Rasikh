import type { ReactNode } from "react";
import { SessionProvider } from "@/lib/session";
import { TabBar } from "@/components/tab-bar";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <div className="mx-auto min-h-dvh max-w-3xl px-4 pb-28 pt-6 sm:px-6">{children}</div>
      <TabBar />
    </SessionProvider>
  );
}
