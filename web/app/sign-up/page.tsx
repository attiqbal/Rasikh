"use client";

import { useEffect, useState } from "react";
import { GraduationCap, Users, type LucideIcon } from "lucide-react";
import { ApiError, post, type AccountType } from "@/lib/api";
import { Button, ErrorNote, Field, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";

// Two ways in (docs/architecture/ACCOUNTS.md): study for yourself, or sign up as a parent and
// add your children. `?as=learner` or `?as=parent` skips the first step.

const PATHS: { type: AccountType; icon: LucideIcon; title: string; body: string }[] = [
  {
    type: "learner",
    icon: GraduationCap,
    title: "I want to study",
    body: "For learners aged 18 or older. You go straight to lessons, practice and mocks.",
  },
  {
    type: "parent",
    icon: Users,
    title: "I'm a parent or guardian",
    body: "Add your children (13 or older), follow each one's progress and choose their plans.",
  },
];

export default function SignUp() {
  const [as, setAs] = useState<AccountType | null>(null);
  const [under18, setUnder18] = useState(false);
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("as");
    if (q === "learner" || q === "parent") setAs(q);
    if (new URLSearchParams(window.location.search).get("ask") === "parent") setUnder18(true);
  }, []);

  if (under18) return <AskAParent onBack={() => setUnder18(false)} />;
  if (!as) {
    return (
      <Shell title="Start free">
        <p className="text-muted-foreground">Who is this account for?</p>
        <ul className="flex flex-col gap-3">
          {PATHS.map((p) => (
            <li key={p.type}>
              <button
                onClick={() => setAs(p.type)}
                className="flex w-full items-start gap-4 rounded-lg bg-card p-5 text-left ring-2 ring-transparent transition-colors hover:ring-primary focus-visible:ring-primary"
              >
                <span aria-hidden className="grid size-12 shrink-0 place-items-center rounded-[14px] bg-primary text-primary-foreground">
                  <p.icon className="size-6" />
                </span>
                <span>
                  <span className="block font-display text-2xl leading-[0.95] text-heading">{p.title}</span>
                  <span className="mt-1 block text-sm text-muted-foreground">{p.body}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
        <p className="text-sm text-muted-foreground">
          Under 18?{" "}
          <button onClick={() => setUnder18(true)} className="font-semibold text-primary underline">
            Ask a parent to sign you up
          </button>
        </p>
        <SignInLink />
      </Shell>
    );
  }
  return <SignUpForm as={as} onBack={() => setAs(null)} />;
}

function SignUpForm({ as, onBack }: { as: AccountType; onBack: () => void }) {
  const learner = as === "learner";
  const [nickname, setNickname] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [terms, setTerms] = useState(false);
  const [adult, setAdult] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await post("/auth/register", {
        email,
        password,
        accepted_terms: terms,
        is_adult: adult,
        account_type: as,
        ...(learner ? { nickname, exam: "sat" } : {}),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign up. Try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <Shell title="Check your email">
        <p>
          We sent a link to <strong>{email}</strong>. Open it to confirm your address, then sign in.
          {learner ? " Your study area is ready as soon as you do." : " Then add your first child."}
        </p>
        <a href="/sign-in" className="font-semibold text-primary underline">
          Go to sign in
        </a>
      </Shell>
    );
  }
  return (
    <Shell title={learner ? "Create your account" : "Create a parent account"}>
      <p className="text-muted-foreground">
        {learner
          ? "Your own account to learn, practise and take mocks. You start with the Digital SAT course."
          : "You hold the account and add each child. We email you to confirm consent for every child aged 13 to 17."}{" "}
        <button onClick={onBack} className="font-semibold text-primary underline">
          Change
        </button>
      </p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        {learner && (
          <Field
            label="What should we call you?"
            required
            maxLength={40}
            autoComplete="nickname"
            hint="A first name or nickname is enough."
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
          />
        )}
        <Field label="Your email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          required
          minLength={15}
          hint="At least 15 characters. A few random words work well."
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
          <span>I am 18 or older.</span>
        </label>
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>I accept the terms of service and have read the privacy policy.</span>
        </label>
        <ErrorNote message={error} />
        <Button disabled={busy || !terms || !adult}>{busy ? "Creating…" : "Create account"}</Button>
      </form>
      <GoogleButton
        label="Or continue with Google"
        disabled={!terms || !adult || (learner && !nickname.trim())}
        start={{
          intent: "sign_up",
          account_type: as,
          accepted_terms: terms,
          is_adult: adult,
          ...(learner ? { nickname, exam: "sat" } : {}),
        }}
      />
      <SignInLink />
    </Shell>
  );
}

/** Learners aged 13 to 17 are added by a parent, who confirms consent by email. */
function AskAParent({ onBack }: { onBack: () => void }) {
  const [copied, setCopied] = useState(false);
  const link = typeof window === "undefined" ? "/sign-up?as=parent" : `${window.location.origin}/sign-up?as=parent`;
  async function share() {
    const text = `Can you set me up on Examutor? Sign up as a parent here and add me: ${link}`;
    try {
      if (navigator.share) await navigator.share({ title: "Examutor", text });
      else {
        await navigator.clipboard.writeText(text);
        setCopied(true);
      }
    } catch {
      // The person closed the share sheet; nothing to do.
    }
  }
  return (
    <Shell title="Ask a parent">
      <p>
        If you are 13 to 17, a parent or guardian creates the account and adds you with your email address. Once they
        confirm by email, you get your own sign-in link: choose a password or continue with Google.
      </p>
      <Button onClick={share}>{copied ? "Copied, now send it to them" : "Send them the link"}</Button>
      <p className="text-sm text-muted-foreground">Examutor is for learners aged 13 and older.</p>
      <button onClick={onBack} className="w-fit font-semibold text-primary underline">
        Back
      </button>
    </Shell>
  );
}

function SignInLink() {
  return (
    <p className="text-sm">
      Already have an account?{" "}
      <a href="/sign-in" className="font-semibold text-primary underline">
        Sign in
      </a>
    </p>
  );
}
