"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, linkError, post } from "@/lib/api";
import { ageText } from "@/lib/age";
import { Button, ErrorNote, Shell } from "@/components/ui";

// What the guardian sees before the one button. It follows the Guardian Consent Agreement
// (docs/legal/guardian-consent.md): who the student is, what is agreed, three separate
// switches that start off, and links to every document.

type Info = { status: "waiting" | "already_confirmed"; student: string; age_band: string; exams: string[] };

const LINK = "font-semibold text-primary underline";

function Inner() {
  const token = useSearchParams().get("token");
  const [info, setInfo] = useState<Info | null>(null);
  const [bad, setBad] = useState<string | null>(token ? null : "This link is missing its code. Use the link in your email.");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [ai, setAi] = useState(false);
  const [research, setResearch] = useState(false);
  const [marketing, setMarketing] = useState(false);

  useEffect(() => {
    if (!token) return;
    post<Info>("/students/consent/peek", { token })
      .then((i) => {
        setInfo(i);
        if (i.status === "already_confirmed") setDone(true);
      })
      .catch((e) => setBad(linkError(e)));
  }, [token]);

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await post("/students/consent/confirm", { token, ai_tutor: ai, research, marketing });
      setDone(true);
    } catch (err) {
      // A double click: the first one worked, so say that instead of "expired".
      if (err instanceof ApiError && err.status === 400) {
        try {
          const again = await post<Info>("/students/consent/peek", { token });
          if (again.status === "already_confirmed") {
            setInfo(again);
            setDone(true);
            return;
          }
        } catch {
          // fall through to the message below
        }
      }
      setError(linkError(err));
    } finally {
      setBusy(false);
    }
  }

  if (bad) {
    return (
      <Shell title="Confirm consent">
        <p role="alert">{bad}</p>
        <p className="text-sm text-muted-foreground">
          Sign in and use <strong>Send the consent email again</strong> on your family page to get a new link.
        </p>
        <a href="/sign-in?next=/app" className={LINK}>Sign in</a>
      </Shell>
    );
  }
  if (!info) {
    return (
      <Shell title="Confirm consent">
        <p>Checking your link…</p>
      </Shell>
    );
  }
  if (done) {
    return (
      <Shell title="Consent recorded">
        <p>
          Thank you. <strong>{info.student}</strong> can now start practising. We emailed you a receipt. You can change
          optional choices at any time on the Privacy page, or withdraw consent by deleting {info.student}&apos;s profile
          there, which ends their access and starts the deletion described in the{" "}
          <a href="/legal/data-retention" className={LINK}>retention policy</a>.
        </p>
        <a href="/sign-in?next=/app" className={LINK}>Open your account</a>
      </Shell>
    );
  }
  return (
    <Shell title="Confirm consent for your student">
      <p>
        You are confirming consent for <strong>{info.student}</strong>, aged {ageText(info.age_band)}
        {info.exams.length ? `, preparing for ${info.exams.join(" and ")}` : ""}.
      </p>
      <section aria-labelledby="agree" className="flex flex-col gap-2 text-sm">
        <h2 id="agree" className="font-semibold text-heading">By confirming you agree, as parent or legal guardian, that:</h2>
        <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-muted-foreground">
          <li>You are {info.student}&apos;s parent or legal guardian and can give this consent.</li>
          <li>
            You have read the <a href="/legal/terms" target="_blank" rel="noopener" className={LINK}>Terms of Service</a> and{" "}
            <a href="/legal/privacy" target="_blank" rel="noopener" className={LINK}>Privacy Policy</a>, and accept the Terms for yourself and for {info.student}&apos;s profile.
          </li>
          <li>Examutor may collect and use the data in the Privacy Policy to provide practice, mock exams, reports and the study plan. We never sell data and never ask for an official test score.</li>
          <li>You will supervise {info.student}&apos;s use, as suits their age.</li>
          <li>Examutor may email you about the account, consent, security and billing. Marketing email is separate and off unless you tick it below.</li>
        </ol>
        <p className="text-muted-foreground">
          The full text is the{" "}
          <a href="/legal/guardian-consent" target="_blank" rel="noopener" className={LINK}>Guardian Consent Agreement</a>. {info.student} is also
          given the <a href="/legal/student-notice" target="_blank" rel="noopener" className={LINK}>Student Notice</a>. You can see, export, correct or
          delete the data, and withdraw consent, at any time. Withdrawing consent ends {info.student}&apos;s access and the data is deleted as the{" "}
          <a href="/legal/data-retention" target="_blank" rel="noopener" className={LINK}>retention policy</a> says.
        </p>
      </section>
      <fieldset className="flex flex-col gap-1 border-t border-hairline pt-3">
        <legend className="mb-1 font-semibold text-heading">Separate choices (all off, change any time)</legend>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={ai} onChange={(e) => setAi(e.target.checked)} />
          <span>
            <strong>AI tutor.</strong> Questions typed to the tutor and the question text are sent to Anthropic, without a name or email. See the{" "}
            <a href="/legal/ai-tutor" target="_blank" rel="noopener" className={LINK}>AI Tutor Terms</a>.
          </span>
        </label>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={research} onChange={(e) => setResearch(e.target.checked)} />
          <span><strong>Improve Examutor.</strong> Use de-identified answers for long-term research into fairer questions and scoring.</span>
        </label>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={marketing} onChange={(e) => setMarketing(e.target.checked)} />
          <span><strong>Marketing email to me.</strong> Product news and offers, to you only.</span>
        </label>
      </fieldset>
      <ErrorNote message={error} />
      <Button onClick={confirm} disabled={busy}>
        {busy ? "Confirming…" : "I confirm as parent or guardian"}
      </Button>
      <p className="text-sm text-muted-foreground">
        Did not expect this? Do not confirm, and write to{" "}
        <a href="mailto:privacy@examutor.com" className={LINK}>privacy@examutor.com</a> so we delete the pending profile.
      </p>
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
