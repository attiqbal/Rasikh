"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, post } from "@/lib/api";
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
      .catch((e) => setState(e instanceof ApiError ? e.message : "Something went wrong."));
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
      {state !== "working" && state !== "ok" && <p role="alert">{state}</p>}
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
