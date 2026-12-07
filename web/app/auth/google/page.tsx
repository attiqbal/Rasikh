"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { afterFreshSignIn } from "@/lib/landing";
import { Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// Google sends the person back here with ?code=&state=. The server checks both and signs in.

type Problem = { message: string; code?: string };

function Inner() {
  const params = useSearchParams();
  const t = useT();
  const [problem, setProblem] = useState<Problem | null>(null);
  useEffect(() => {
    const code = params.get("code");
    const state = params.get("state");
    if (!code || !state) {
      setProblem({ message: params.get("error") ? t("google.cancelled") : t("google.incomplete") });
      return;
    }
    post<{ csrf_token: string }>("/auth/google/finish", { code, state })
      .then(async (r) => {
        csrf.set(r.csrf_token);
        window.location.replace(afterFreshSignIn(null, await get<Me>("/me").catch(() => null)));
      })
      .catch((e) =>
        setProblem(e instanceof ApiError ? { message: e.message, code: e.code } : { message: t("google.wrong") }),
      );
  }, [params, t]);
  return (
    <Shell title={problem ? t("google.failed") : t("google.signingIn")}>
      {!problem && <p>{t("google.moment")}</p>}
      {problem && (
        <>
          <p role="alert">{problem.message}</p>
          {problem.code === "ask_a_parent" && (
            <a href="/sign-up?ask=parent" className="font-semibold text-primary underline">
              {t("google.askParent")}
            </a>
          )}
          {problem.code === "no_account" && (
            <a href="/sign-up" className="font-semibold text-primary underline">
              {t("auth.createAccount")}
            </a>
          )}
          <a href="/sign-in" className="font-semibold text-primary underline">
            {t("reset.back")}
          </a>
        </>
      )}
    </Shell>
  );
}

export default function GoogleReturn() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
