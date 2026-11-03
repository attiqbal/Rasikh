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
      className="fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-20 mx-auto max-w-xl rounded-full bg-[#232323] p-1.5"
    >
      <ul className="flex items-center justify-between gap-1">
        {tabs.map(({ href, label, icon: Icon }) => {
          const active = href === "/app" ? path === "/app" : path.startsWith(href);
          return (
            <li key={href}>
              <a
                href={href}
                aria-current={active ? "page" : undefined}
                className={`relative flex min-h-12 min-w-14 flex-col items-center justify-center gap-0.5 rounded-full px-3 text-[11px] font-medium transition-colors ${active ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-heading"}`}
              >
                <Icon aria-hidden className="size-5" strokeWidth={2} />
                {label}
              </a>
            </li>
          );
        })}
        <li>
          <button
            onClick={signOut}
            className="flex min-h-12 min-w-14 flex-col items-center justify-center rounded-full px-3 text-[11px] font-medium text-muted-foreground hover:text-heading"
          >
            Sign out
          </button>
        </li>
      </ul>
    </nav>
  );
}
