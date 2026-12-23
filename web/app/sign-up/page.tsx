"use client";

import { useEffect, useState } from "react";
import { wantedPackage } from "@/lib/landing";
import { GraduationCap, School, Users, type LucideIcon } from "lucide-react";
import { ApiError, csrf, get, post, type AccountType, type Me } from "@/lib/api";
import { afterSignIn } from "@/lib/landing";
import { ResendConfirmation } from "@/components/resend-confirmation";
import { Button, CourseSelect, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";
import { liveExams } from "@/lib/catalogue";
import { GoogleButton } from "@/components/google-button";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

// Three ways in (docs/architecture/ACCOUNTS.md). With a school: a parent, teacher or leader makes
// the account and the school links it. For exam preparation: study for yourself, or sign up as a
// parent and add your children. `?as=school`, `?as=learner` or `?as=parent` skips the first step,
// and `?course=gre` (from a course page) starts a learner on that course instead of the Digital SAT.

// Message keys under signUp.paths.
type Way = AccountType | "school";
const PATHS: { type: Way; icon: LucideIcon }[] = [
  { type: "school", icon: School },
  { type: "learner", icon: GraduationCap },
  { type: "parent", icon: Users },
];

export default function SignUp() {
  const t = useT();
  const [as, setAs] = useState<Way | null>(null);
  const [under18, setUnder18] = useState(false);
  const [course, setCourse] = useState("sat");
  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    const q = query.get("as");
    if (q === "school" || q === "learner" || q === "parent") setAs(q);
    if (query.get("ask") === "parent") setUnder18(true);
    const c = query.get("course");
    if (c && liveExams.some((e) => e.id === c)) setCourse(c);
    // Came from a package on the Packages page: remember it, so the first sign-in opens the
    // payment page with it chosen.
    wantedPackage.set(query.get("package"));
  }, []);

  // Already signed in: there is nothing to sign up for, so carry on to the study area.
  useEffect(() => {
    if (!csrf.get()) return;
    get<Me>("/me")
      .then((me) => window.location.replace(afterSignIn(null, me)))
      .catch(() => undefined);
  }, []);

  if (under18) return <AskAParent onBack={() => setUnder18(false)} />;
  if (!as) {
    return (
      <Shell title={t("signUp.titleNew")}>
        <p className="text-muted-foreground">{t("signUp.whoFor")}</p>
        <ul className="flex flex-col gap-3">
          {PATHS.map((p) => (
            <li key={p.type}>
              <button
                onClick={() => setAs(p.type)}
                className="flex w-full items-start gap-4 rounded-lg bg-card p-5 text-start ring-2 ring-transparent transition-colors hover:ring-primary focus-visible:ring-primary"
              >
                <span aria-hidden className="grid size-12 shrink-0 place-items-center rounded-[14px] bg-primary text-primary-foreground">
                  <p.icon className="size-6" />
                </span>
                <span>
                  <span className="block font-display text-2xl leading-[0.95] text-heading">{t(`signUp.paths.${p.type}.title`)}</span>
                  <span className="mt-1 block text-sm text-muted-foreground">{t(`signUp.paths.${p.type}.body`)}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
        <a href="/pupil-sign-in" className="inline-flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline">{t("signUp.pupilLink")}</a>
        <p className="text-sm text-muted-foreground">
          {t("signUp.under18")}{" "}
          <button onClick={() => setUnder18(true)} className="inline-flex min-h-11 items-center font-semibold text-primary underline">
            {t("signUp.askParentToSignUp")}
          </button>
        </p>
        <SignInLink />
      </Shell>
    );
  }
  return <SignUpForm as={as} course={course} onCourse={setCourse} onBack={() => setAs(null)} />;
}

function SignUpForm({ as, course, onCourse, onBack }: { as: Way; course: string; onCourse: (exam: string) => void; onBack: () => void }) {
  const learner = as === "learner";
  const school = as === "school";
  // The school decides what this account may see; until then it is an adult account with nothing in it.
  const accountType: AccountType = learner ? "learner" : "parent";
  const t = useT();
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
        account_type: accountType,
        ...(learner ? { nickname, exam: course } : {}),
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("signUp.failed"));
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <Shell title={t("signUp.checkEmail")}>
        <p>
          {richT(t("signUp.sentLink"), { email: <strong>{email}</strong> })}{" "}
          {learner ? t("signUp.studyAreaReady") : school ? t("signUp.thenSchool") : t("signUp.thenAddChild")}
        </p>
        <details className="text-sm">
          <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold text-primary underline">
            {t("signUp.didNotGetIt")}
          </summary>
          <div className="mt-2 flex flex-col gap-3">
            <p className="text-muted-foreground">{t("signUp.resendHint")}</p>
            <ResendConfirmation initialEmail={email} />
          </div>
        </details>
        <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          {t("signUp.goToSignIn")}
        </a>
      </Shell>
    );
  }
  return (
    <Shell title={learner ? t("signUp.createYours") : school ? t("signUp.createSchool") : t("signUp.createParent")}>
      <p className="text-muted-foreground">
        {learner
          ? t("signUp.learnerIntro")
          : school ? t("signUp.schoolIntro") : t("signUp.parentIntro")}{" "}
        <button onClick={onBack} className="font-semibold text-primary underline">
          {t("signUp.change")}
        </button>
      </p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        {learner && (
          <Field
            label={t("signUp.nickname")}
            required
            maxLength={40}
            autoComplete="nickname"
            hint={t("signUp.nicknameHint")}
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
          />
        )}
        {learner && <CourseSelect value={course} onChange={onCourse} />}
        <Field label={t("signUp.yourEmail")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordField
          label={t("auth.password")}
          autoComplete="new-password"
          required
          minLength={15}
          hint={t("signUp.passwordHint")}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
          <span>{t("signUp.adult")}</span>
        </label>
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            {richT(t("signUp.acceptTerms"), {
              terms: <a href="/legal/terms" target="_blank" rel="noopener" className="font-semibold text-primary underline">{t("signUp.terms")}</a>,
              privacy: <a href="/legal/privacy" target="_blank" rel="noopener" className="font-semibold text-primary underline">{t("signUp.privacyPolicy")}</a>,
            })}
          </span>
        </label>
        <ErrorNote message={error} />
        {(!terms || !adult) && <p className="text-sm text-muted-foreground">{t("signUp.tickBoth")}</p>}
        <Button disabled={busy || !terms || !adult}>{busy ? t("signUp.creating") : t("signUp.createAccount")}</Button>
      </form>
      <GoogleButton
        label={t("signUp.orGoogle")}
        disabled={!terms || !adult || (learner && !nickname.trim())}
        start={{
          intent: "sign_up",
          account_type: accountType,
          accepted_terms: terms,
          is_adult: adult,
          ...(learner ? { nickname, exam: course } : {}),
        }}
      />
      <SignInLink />
    </Shell>
  );
}

/** Learners aged 13 to 17 are added by a parent, who confirms consent by email. */
function AskAParent({ onBack }: { onBack: () => void }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  const link = typeof window === "undefined" ? "/sign-up?as=parent" : `${window.location.origin}/sign-up?as=parent`;
  async function share() {
    const text = t("signUp.askParentMessage", { name: t("common.brand"), link });
    try {
      if (navigator.share) await navigator.share({ title: t("common.brand"), text });
      else {
        await navigator.clipboard.writeText(text);
        setCopied(true);
      }
    } catch {
      // The person closed the share sheet; nothing to do.
    }
  }
  return (
    <Shell title={t("signUp.askParent")}>
      <p>
        {t("signUp.askParentBody")}
      </p>
      <Button onClick={share}>{copied ? t("signUp.copied") : t("signUp.sendLink")}</Button>
      <p className="text-sm text-muted-foreground">{t("signUp.ageLimit", { name: t("common.brand") })}</p>
      <button onClick={onBack} className="w-fit font-semibold text-primary underline">
        {t("signUp.back")}
      </button>
    </Shell>
  );
}

function SignInLink() {
  const t = useT();
  return (
    <p className="text-sm">
      {t("signUp.haveAccount")}{" "}
      <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
        {t("auth.signIn")}
      </a>
    </p>
  );
}
