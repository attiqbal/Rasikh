"use client";

import { usePathname } from "next/navigation";
import { BookOpen, GraduationCap, Home, Timer } from "lucide-react";
import { ApiError, csrf, post } from "@/lib/api";

// Phone-first bottom navigation. It hides during an exam (focus mode has its own bars).
export function TabBar() {
  const path = usePathname();
  if (path.startsWith("/app/exam/") && !path.endsWith("/report")) return null;
  const tabs = [
    { href: "/app", label: "Home", icon: Home },
    { href: "/app/learn", label: "Learn", icon: GraduationCap },
    { href: "/app/practice", label: "Practice", icon: BookOpen },
    { href: "/app/exam", label: "Mock", icon: Timer },
  ];
  async function signOut() {
    try {
      await post("/auth/logout");
    } catch (e) {
      if (!(e instanceof ApiError)) throw e;
    }
    csrf.clear();
    window.location.href = "/";
  }
  return (
    <nav
      aria-label="Main"
      className="pb-safe fixed inset-x-0 bottom-0 z-20 border-t border-border bg-card px-2 pt-2"
    >
      <ul className="mx-auto flex max-w-3xl items-center justify-around">
        {tabs.map(({ href, label, icon: Icon }) => {
          const active = href === "/app" ? path === "/app" : path.startsWith(href);
          return (
            <li key={href}>
              <a
                href={href}
                aria-current={active ? "page" : undefined}
                className={`relative flex min-h-12 min-w-16 flex-col items-center justify-center gap-1 rounded-sm px-2 text-xs font-medium transition-colors ${active ? "text-primary" : "text-muted-foreground hover:text-heading"}`}
              >
                {active && <span aria-hidden className="absolute -top-2 h-0.5 w-8 rounded-full bg-primary" />}
                <Icon aria-hidden className="size-5" strokeWidth={1.5} />
                {label}
              </a>
            </li>
          );
        })}
        <li>
          <button
            onClick={signOut}
            className="flex min-h-12 min-w-16 flex-col items-center justify-center rounded-sm px-2 text-xs font-medium text-muted-foreground hover:text-heading"
          >
            Sign out
          </button>
        </li>
      </ul>
    </nav>
  );
}
