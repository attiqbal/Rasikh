"use client";

// Where the school's LMS lands after a launch (LTI 1.3). The one-time code travels in the address
// fragment, so it never reaches a server log. Someone linked already is signed in; anyone else
// signs in to Rasikh once, and their LMS account is linked to them when they come back.

import { useEffect, useRef, useState } from "react";
import { ErrorNote, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { csrf, get } from "@/lib/api";
import { b10Api } from "@/lib/b10";
import { safeNext } from "@/lib/landing";


/** Only a page of this site, never another address; home when the LMS named none. */
const safe = (path: string) => (path === "/" ? "/app" : safeNext(path) ?? "/app");

export default function LtiContinue() {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return; // the code works once
    started.current = true;
    const code = new URLSearchParams(window.location.hash.slice(1)).get("code");
    window.history.replaceState(null, "", window.location.pathname);
    if (!code) { setError(t("lti.expired")); return; }
    (async () => {
      try {
        const r = await b10Api.launch(code);
        if (r.status === "signed_in" && r.csrf_token) {
          csrf.set(r.csrf_token);
          window.location.replace(safe(r.path));
          return;
        }
        setLink(code);
      } catch { setError(t("lti.expired")); }
    })();
  }, [t]);
  async function finish() {
    if (!link) return;
    setError(null);
    try { await get("/me"); } catch { setError(t("lti.signInFirst")); return; }
    try { window.location.replace(safe((await b10Api.linkLaunch(link)).path)); } catch { setError(t("lti.notYours")); }
  }
  return (
    <Shell title={t("lti.title")}>
      <ErrorNote message={error} />
      {!error && !link && <p role="status">{t("lti.opening")}</p>}
      {link && (
        <div className="flex flex-col gap-4">
          <p>{t("lti.linkIntro")}</p>
          <ol className="flex list-decimal flex-col gap-2 ps-6">
            <li><a href="/sign-in" target="_blank" rel="noopener" className="inline-flex min-h-11 items-center underline">{t("lti.staff")}</a> {t("lti.or")} <a href="/pupil-sign-in" target="_blank" rel="noopener" className="inline-flex min-h-11 items-center underline">{t("lti.pupil")}</a></li>
            <li>{t("lti.comeBack")}</li>
          </ol>
          <button type="button" onClick={finish} className="min-h-12 rounded-full bg-primary px-6 font-semibold text-primary-foreground">{t("lti.link")}</button>
        </div>
      )}
    </Shell>
  );
}
