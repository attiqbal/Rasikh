"use client";

import { useState } from "react";
import { Ticket } from "lucide-react";
import type { SitePackage } from "@/lib/packages";
import { useT } from "@/components/i18n-provider";

/**
 * "Have a voucher code?" on the public Packages page. Codes are checked by the server for a
 * signed-in student, so this hands the code and package to Packages and codes in the account
 * (signing in first if needed), where it is checked and used.
 */
export function CodeBox({ packages }: { packages: SitePackage[] }) {
  const sold = packages.filter((p) => p.kind !== "free");
  const t = useT();
  const [code, setCode] = useState("");
  const [pkg, setPkg] = useState(sold.find((p) => p.highlight)?.id ?? sold[0]?.id ?? "");
  return (
    <form
      action="/app/packages"
      method="get"
      className="flex flex-col gap-4 rounded-[var(--radius-lg)] border-2 border-dashed border-hairline p-5 md:flex-row md:items-end md:p-6"
    >
      <div className="flex items-center gap-3 md:w-64">
        <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground">
          <Ticket className="size-5" />
        </span>
        <span>
          <span id="code-title" className="block font-semibold text-heading">{t("codeBox.title")}</span>
          <span className="text-sm text-muted-foreground">{t("codeBox.from")}</span>
        </span>
      </div>
      <label className="grid flex-1 gap-1.5 text-sm font-medium text-heading">
        {t("codeBox.code")}
        <input
          name="code"
          value={code}
          onChange={(e) => setCode(e.target.value.toUpperCase())}
          required
          autoComplete="off"
          spellCheck={false}
          maxLength={40}
          placeholder={t("codeBox.placeholder")}
          dir="ltr"
          className="min-h-12 rounded-full border-2 border-border bg-background px-5 font-mono uppercase tracking-wider text-heading placeholder:normal-case placeholder:tracking-normal placeholder:text-muted-foreground"
        />
      </label>
      <label className="grid gap-1.5 text-sm font-medium text-heading md:w-56">
        {t("codeBox.for")}
        <select
          name="package"
          value={pkg}
          onChange={(e) => setPkg(e.target.value)}
          className="min-h-12 rounded-full border-2 border-border bg-background px-4 text-heading"
        >
          {sold.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      </label>
      <button type="submit" className="min-h-12 rounded-full bg-primary px-6 font-semibold text-primary-foreground hover:brightness-105">
        {t("codeBox.use")}
      </button>
    </form>
  );
}
