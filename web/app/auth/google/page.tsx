"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { afterFreshSignIn } from "@/lib/landing";
import { Shell } from "@/components/ui";

// Google sends the person back here with ?code=&state=. The server checks both and signs in.

type Problem = { message: string; code?: string };

function Inner() {
  const params = useSearchParams();
  const [problem, setProblem] = useState<Problem | null>(null);
  useEffect(() => {
    const code = params.get("code");
    const state = params.get("state");
    if (!code || !state) {
      setProblem({ message: params.get("error") ? "Google sign-in was cancelled." : "This sign-in link is incomplete." });
      return;
    }
    post<{ csrf_token: string }>("/auth/google/finish", { code, state })
      .then(async (r) => {
        csrf.set(r.csrf_token);
        window.location.replace(afterFreshSignIn(null, await get<Me>("/me").catch(() => null)));
      })
      .catch((e) =>
        setProblem(e instanceof ApiError ? { message: e.message, code: e.code } : { message: "Something went wrong. Try again." }),
      );
  }, [params]);
  return (
    <Shell title={problem ? "That did not work" : "Signing you in"}>
      {!problem && <p>One moment…</p>}
      {problem && (
        <>
          <p role="alert">{problem.message}</p>
          {problem.code === "ask_a_parent" && (
            <a href="/sign-up?ask=parent" className="font-semibold text-primary underline">
              Ask a parent to add you
            </a>
          )}
          {problem.code === "no_account" && (
            <a href="/sign-up" className="font-semibold text-primary underline">
              Create an account
            </a>
          )}
          <a href="/sign-in" className="font-semibold text-primary underline">
            Back to sign in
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
