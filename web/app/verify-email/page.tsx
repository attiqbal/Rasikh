"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { linkError, post } from "@/lib/api";
import { Shell } from "@/components/ui";

function Inner() {
  const token = useSearchParams().get("token");
  const [state, setState] = useState<"working" | "ok" | string>("working");
  useEffect(() => {
    if (!token) {
      setState("This link is missing its code.");
      return;
    }
    post("/auth/verify-email", { token })
      .then(() => setState("ok"))
      .catch((e) => setState(linkError(e)));
  }, [token]);
  return (
    <Shell title="Confirm your email">
      {state === "working" && <p>Checking your link…</p>}
      {state === "ok" && (
        <>
          <p>Your email is confirmed.</p>
          <a href="/sign-in" className="font-semibold text-primary underline">
            Sign in
          </a>
        </>
      )}
      {state !== "working" && state !== "ok" && (
        <>
          <p role="alert">{state}</p>
          <p className="text-sm text-muted-foreground">
            Confirmation links work once and then expire. If you already confirmed, just sign in. If the link has
            expired, reset your password: the reset email confirms your address too.
          </p>
          <p className="flex flex-col text-sm">
            <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
              Sign in
            </a>
            <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
              Reset my password
            </a>
          </p>
        </>
      )}
    </Shell>
  );
}

export default function VerifyEmail() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
