import type { Metadata } from "next";
import type { ReactNode } from "react";
import { pageMeta } from "@/lib/site";

// The page itself is a client component, so its metadata lives here.
export const metadata: Metadata = pageMeta("/sign-up", "Sign up free", "Create a free Examutor account as a learner or as a parent. Practice, lessons, videos and mock exams included.");

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
