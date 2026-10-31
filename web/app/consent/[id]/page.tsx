"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, post } from "@/lib/api";
import { Button, ErrorNote, Shell } from "@/components/ui";

function Inner() {
  const token = useSearchParams().get("token");
  const [error, setError] = useState<string | null>(null);
  const [student, setStudent] = useState<string | null>(null);

  async function confirm() {
    setError(null);
    try {
      const r = await post<{ student: string }>("/students/consent/confirm", { token });
      setStudent(r.student);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    }
  }

  if (student) {
    return (
      <Shell title="Consent recorded">
        <p>
          Thank you. <strong>{student}</strong> can now start practising. You can change optional
          choices, or withdraw consent, at any time in your account settings.
        </p>
        <a href="/sign-in" className="font-semibold text-primary underline">
          Open your account
        </a>
      </Shell>
    );
  }
  return (
    <Shell title="Confirm consent for your student">
      <p>
        By confirming, you agree, as parent or guardian, to Examutor collecting your student&apos;s
        practice answers and timings to run practice and mock exams and to show progress. We never
        sell data and never ask for an official SAT score. AI tutoring, research use and marketing
        are separate switches and stay off until you turn them on.
      </p>
      <ErrorNote message={error} />
      <Button onClick={confirm} disabled={!token}>
        I confirm as parent or guardian
      </Button>
      {!token && <p role="alert">This link is missing its code. Use the link in your email.</p>}
    </Shell>
  );
}

export default function Consent() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
