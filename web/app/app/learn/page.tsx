"use client";
import { ChooseStudent } from "@/components/choose-student";
import { useT } from "@/components/i18n-provider";
export default function LearnIndex() {
  const t = useT();
  return (
    <ChooseStudent title={t("learn.for")} to="/lessons">
      <a href="/app/traps" className="block rounded-lg border-2 border-primary bg-card p-5">
        <span className="block font-display text-2xl leading-[0.95]">{t("learn.trapGuide")}</span>
        <span className="block text-sm text-muted-foreground">
          {t("learn.trapGuideCard")}
        </span>
      </a>
    </ChooseStudent>
  );
}
