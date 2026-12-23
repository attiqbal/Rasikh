"use client";

// The national view on synthetic data (Rasikh WS10): fictional schools and generated results
// only. The API's demo routes refuse anything else, and the banner says so on every view.

import { LanguageToggle } from "@/components/ui";
import { NationalView } from "@/components/national-view";
import { useT } from "@/components/i18n-provider";
import { nationalDemo } from "@/lib/national-api";

export default function NationalDemo() {
  const t = useT();
  return (
    <main id="main" className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8">
      <NationalView calls={nationalDemo} title={t("national.title")} empty={t("national.noDemo")} heading={<LanguageToggle />} />
    </main>
  );
}
