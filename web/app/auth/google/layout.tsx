import type { Metadata } from "next";
import type { ReactNode } from "react";
import { NO_INDEX } from "@/lib/site";

export const metadata: Metadata = { title: "Signing in", robots: NO_INDEX };

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
