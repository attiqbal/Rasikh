import type { Metadata } from "next";
import type { ReactNode } from "react";
import { NO_INDEX } from "@/lib/site";

// The national demo runs on generated data for a ministry conversation: never indexed.
export const metadata: Metadata = { title: "National view (synthetic demo)", robots: NO_INDEX };

export default function NationalDemoLayout({ children }: { children: ReactNode }) {
  return children;
}
