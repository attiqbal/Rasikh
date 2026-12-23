"use client";

import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { csrf, get, type Me } from "@/lib/api";
import { homeFor } from "@/lib/landing";
import { useT } from "@/components/i18n-provider";

// The public pages are static, so on their own they always look signed out, even when the
// browser still holds a valid sign-in. These pieces ask the API once (only when this browser has
// signed in before, so new visitors make no extra call) and treat a returning person as signed in.

/** The signed-in account, null when signed out, undefined while still checking. */
export function useSignedIn(): Me | null | undefined {
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  useEffect(() => {
    let hint: string | null = null;
    try {
      hint = csrf.get();
    } catch {
      // Storage blocked (private mode): treat as signed out.
    }
    if (!hint) {
      setMe(null);
      return;
    }
    let live = true;
    get<Me>("/me")
      .then((m) => live && setMe(m))
      .catch(() => live && setMe(null));
    return () => {
      live = false;
    };
  }, []);
  return me;
}

/** On the home page: someone already signed in goes straight to their study area. */
export function SendSignedInHome() {
  const me = useSignedIn();
  useEffect(() => {
    if (me) window.location.replace(homeFor(me));
  }, [me]);
  return null;
}

/** The last slot of the phone tab bar: Start free, or the study area for someone signed in. */
export function TabBarAccount() {
  const t = useT();
  const me = useSignedIn();
  return (
    <a href={me ? homeFor(me) : "/sign-up"} className="flex min-h-14 flex-col items-center justify-center gap-1 rounded-2xl bg-primary text-[11px] font-semibold text-primary-foreground">
      <ArrowRight aria-hidden className="size-5" />
      {me ? t("visitor.myArea") : t("visitor.startFree")}
    </a>
  );
}

/** Header buttons: Sign in and Start free (the sign-up page), or one "My study area" link when signed in. */
export function HeaderAccount() {
  const t = useT();
  const me = useSignedIn();
  if (me) {
    return (
      <a
        href={homeFor(me)}
        className="inline-flex min-h-10 items-center gap-1.5 rounded-full bg-primary px-4 text-primary-foreground hover:brightness-105"
      >
        {t("visitor.studyArea")} <ArrowRight aria-hidden className="size-4" />
      </a>
    );
  }
  return (
    <>
      <a href="/sign-in" className="inline-flex min-h-10 items-center rounded-full px-3 hover:bg-[#333]">
        {t("auth.signIn")}
      </a>
      <a
        href="/sign-up"
        className="hidden min-h-10 items-center gap-1.5 rounded-full bg-primary px-4 text-primary-foreground hover:brightness-105 sm:inline-flex"
      >
        {t("visitor.startFree")} <ArrowRight aria-hidden className="size-4" />
      </a>
    </>
  );
}

/** The school site's header button: Sign in, or back into the app for someone signed in. */
export function SchoolHeaderAccount() {
  const t = useT();
  const me = useSignedIn();
  return (
    <a href={me ? homeFor(me) : "/sign-in"} className="inline-flex min-h-10 items-center gap-1.5 whitespace-nowrap rounded-full bg-primary px-4 text-primary-foreground hover:brightness-105">
      {me ? t("schoolSite.app") : t("auth.signIn")} <ArrowRight aria-hidden className="hidden size-4 sm:block" />
    </a>
  );
}
