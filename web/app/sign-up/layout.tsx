import type { Metadata } from "next";
import type { ReactNode } from "react";
import { pageMeta } from "@/lib/site";

// The page itself is a client component, so its metadata lives here.
export const metadata: Metadata = pageMeta("/sign-up", "Create an account", "For parents, teachers and school leaders whose school uses Rasikh, and for learners preparing for the SAT, GRE or GMAT.");

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
