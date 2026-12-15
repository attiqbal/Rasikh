"use client";

// B4: Microsoft or Google sends staff back here with ?code=&state=. The server checks both,
// then either signs in, asks for the second step, or (for a link from Security) links the account.

import { Suspense, useEffect, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { afterFreshSignIn } from "@/lib/landing";
import { Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { type Challenge, isChallenge, SecondStep } from "@/components/b4/second-step";

type Finished = { csrf_token: string } | Challenge | { linked: true };

function Inner() {
  const params = useSearchParams();
  const { provider } = useParams<{ provider: string }>();
  const t = useT();
  const [problem, setProblem] = useState<string | null>(null);
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [linked, setLinked] = useState(false);

  async function signedIn(token: string) {
    csrf.set(token);
    window.location.replace(afterFreshSignIn(null, await get<Me>("/me").catch(() => null)));
  }

  useEffect(() => {
    const code = params.get("code");
    const state = params.get("state");
    if (!code || !state) {
      setProblem(t("b4.ssoCancelled"));
      return;
    }
    // national-id: the national digital ID slot (B4 part 2) has its own endpoint.
    const finish = provider === "national-id" ? "/auth/national-id/finish" : `/auth/sso/${provider}/finish`;
    post<Finished>(finish, { code, state })
      .then((r) => {
        if (isChallenge(r)) return setChallenge(r);
        if ("linked" in r) {
          setLinked(true);
          window.location.replace("/app/account");
          return;
        }
        return signedIn(r.csrf_token);
      })
      .catch((e) => setProblem(e instanceof ApiError && e.code === "not_linked" ? t("b4.notLinked") : t("b4.ssoCancelled")));
    // Run once: the code can be used only one time.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (challenge) {
    return (
      <Shell title={t("auth.signIn")}>
        <SecondStep challenge={challenge} onSignedIn={signedIn} />
      </Shell>
    );
  }
  return (
    <Shell title={problem ? t("b4.ssoFailed") : t("b4.ssoSigningIn")}>
      {linked && <p role="status">{t("b4.linked")}</p>}
      {problem && (
        <>
          <p role="alert">{problem}</p>
          <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
            {t("b4.backToSignIn")}
          </a>
        </>
      )}
    </Shell>
  );
}

export default function SsoReturn() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
