"use client";

// B4: "Sign in with your school account" (Microsoft Entra or Google Workspace), shown only for
// the providers the server has set up.

import { useEffect, useState } from "react";
import { get, post } from "@/lib/api";
import { Button } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

type Providers = { microsoft: boolean; google: boolean };

export function SchoolSignIn() {
  const t = useT();
  const [providers, setProviders] = useState<Providers | null>(null);
  useEffect(() => {
    get<Providers>("/auth/sso").then(setProviders).catch(() => setProviders(null));
  }, []);
  if (!providers || (!providers.microsoft && !providers.google)) return null;

  async function go(provider: "microsoft" | "google") {
    const r = await post<{ url: string }>(`/auth/sso/${provider}/start`);
    window.location.href = r.url;
  }

  return (
    <section aria-labelledby="b4-school" className="flex flex-col gap-2">
      <h2 id="b4-school" className="text-sm font-medium text-heading">{t("b4.schoolAccount")}</h2>
      {providers.microsoft && (
        <Button type="button" variant="ghost" onClick={() => go("microsoft")}>{t("b4.withMicrosoft")}</Button>
      )}
      {providers.google && (
        <Button type="button" variant="ghost" onClick={() => go("google")}>{t("b4.withGoogle")}</Button>
      )}
    </section>
  );
}
