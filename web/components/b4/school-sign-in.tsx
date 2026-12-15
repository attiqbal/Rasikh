"use client";

// B4: "Sign in with your school account" (Microsoft Entra or Google Workspace), shown only for
// the providers the server has set up.

import { useEffect, useState } from "react";
import { get, post } from "@/lib/api";
import { Btn } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";

type Providers = { microsoft: boolean; google: boolean; national_id?: boolean };

export function SchoolSignIn() {
  const t = useT();
  const [providers, setProviders] = useState<Providers | null>(null);
  useEffect(() => {
    get<Providers>("/auth/sso").then(setProviders).catch(() => setProviders(null));
  }, []);
  if (!providers || (!providers.microsoft && !providers.google && !providers.national_id)) return null;

  async function go(provider: "microsoft" | "google" | "national-id") {
    const r = await post<{ url: string }>(provider === "national-id" ? "/auth/national-id/start" : `/auth/sso/${provider}/start`);
    window.location.href = r.url;
  }

  return (
    <section aria-labelledby="b4-school" className="flex flex-col gap-2">
      <h2 id="b4-school" className="text-sm font-medium text-heading">{t("b4.schoolAccount")}</h2>
      {providers.microsoft && (
        <Btn tone="outline" onClick={() => go("microsoft")}>{t("b4.withMicrosoft")}</Btn>
      )}
      {providers.google && (
        <Btn tone="outline" onClick={() => go("google")}>{t("b4.withGoogle")}</Btn>
      )}
      {providers.national_id && (
        <Btn tone="outline" onClick={() => go("national-id")}>{t("b4.withNationalId")}</Btn>
      )}
    </section>
  );
}
