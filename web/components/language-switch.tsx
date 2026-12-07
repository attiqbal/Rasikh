"use client";

import { useState } from "react";
import { Check } from "lucide-react";
import { ApiError, put } from "@/lib/api";
import { LOCALE_COOKIE, type Locale } from "@/lib/i18n";
import { useLocale, useT } from "@/components/i18n-provider";

// Each language is named in itself, so a person who cannot read the current one can still find theirs.
const CHOICES: { locale: Locale; name: string }[] = [
  { locale: "ar", name: "العربية" },
  { locale: "en", name: "English" },
];

/** Keep the choice on this device for a signed-out visitor; the server sets the same cookie on sign-in. */
export function rememberLocale(locale: Locale) {
  document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=${365 * 86400}; samesite=lax`;
}

/**
 * Interface language, in the account menu (WS1). Signed in, the choice is saved on the account
 * (PUT /me/locale), so it follows the person to another device; signed out, only this device keeps it.
 * The page then reloads, because the server draws each page in one language and direction.
 */
export function LanguageSwitch({ signedIn = true }: { signedIn?: boolean }) {
  const current = useLocale();
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function choose(locale: Locale) {
    if (locale === current || busy) return;
    setBusy(true);
    setError(null);
    rememberLocale(locale);
    try {
      if (signedIn) await put("/me/locale", { locale });
    } catch (e) {
      // The device keeps the choice even if the account could not be updated.
      if (!(e instanceof ApiError) || e.status !== 401) {
        setError(t("nav.languageSaveFailed"));
        setBusy(false);
        return;
      }
    }
    window.location.reload();
  }

  return (
    <div role="group" aria-label={t("nav.language")}>
      <p className="eyebrow px-4 pb-1 pt-2 text-muted-foreground">{t("nav.language")}</p>
      <ul>
        {CHOICES.map((c) => {
          const on = c.locale === current;
          return (
            <li key={c.locale}>
              <button
                type="button"
                lang={c.locale}
                onClick={() => choose(c.locale)}
                aria-pressed={on}
                disabled={busy}
                className={`flex min-h-11 w-full items-center justify-between rounded-full px-4 text-start disabled:opacity-50 ${on ? "font-semibold text-heading" : "hover:bg-[#333]"}`}
              >
                {c.name}
                {on && <Check aria-hidden className="size-4 text-primary" />}
              </button>
            </li>
          );
        })}
      </ul>
      {error && <p role="alert" className="px-4 pb-1 text-xs text-danger">{error}</p>}
    </div>
  );
}
