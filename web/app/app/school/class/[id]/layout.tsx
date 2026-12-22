"use client";

// The class page shell (Rasikh 2031 B1): one set of tabs for everything about a class. Tabs that
// another stream has not shipped yet show as "coming" and are not links (lib/class-tabs.ts).

import { use, useEffect, useRef, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useT } from "@/components/i18n-provider";
import { CLASS_TABS } from "@/lib/class-tabs";

export default function ClassLayout({ children, params }: { children: ReactNode; params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const path = usePathname();
  const base = `/app/school/class/${id}`;
  // On a narrow screen the open tab can sit outside the strip: bring it into view.
  const list = useRef<HTMLUListElement>(null);
  useEffect(() => { list.current?.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "center" }); }, [path]);
  return (
    <div className="flex flex-col gap-6">
      <nav aria-label={t("b1.tabs.label")} className="overflow-x-auto border-b border-border">
        <ul ref={list} className="flex min-w-max gap-1">
          {CLASS_TABS.map((tab) => {
            const href = `${base}${tab.path}`;
            const active = tab.path === "" ? path === base : path?.startsWith(href);
            return (
              <li key={tab.key}>
                {tab.ready ? (
                  <Link href={href} aria-current={active ? "page" : undefined}
                    className={`inline-flex min-h-11 items-center border-b-2 px-4 font-medium ${active ? "border-primary text-heading" : "border-transparent text-muted-foreground hover:text-heading"}`}>
                    {t(`b1.tabs.${tab.key}`)}
                  </Link>
                ) : (
                  <span className="inline-flex min-h-11 items-center gap-2 px-4 text-muted-foreground" aria-disabled="true">
                    {t(`b1.tabs.${tab.key}`)}
                    <span className="rounded-full border border-border px-2 text-xs">{t("b1.tabs.coming")}</span>
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      </nav>
      {children}
    </div>
  );
}
