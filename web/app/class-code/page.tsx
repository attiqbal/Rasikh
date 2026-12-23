"use client";

// A pupil joins their class with the code from their teacher (Rasikh WS3): a first name and an
// initial, no email. If the teacher listed the name the sign-in comes at once; otherwise the
// page waits for the teacher. The sign-in is shown once, on the device that asked for it. Only
// the ticket for the request is kept, for this tab alone: class devices are shared, so closing
// the tab must not leave one child's sign-in for the next. The teacher can always give a new one.

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/api";
import { Button, ErrorNote, Field, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { schoolsApi, type SignIn } from "@/lib/schools";

const TICKET = "rasikh.join-ticket";
const CHECK_EVERY = 10_000;

function kept(): string | null {
  try { return sessionStorage.getItem(TICKET); } catch { return null; }
}
function keep(ticket: string | null) {
  try { if (ticket) sessionStorage.setItem(TICKET, ticket); else sessionStorage.removeItem(TICKET); } catch { /* private browsing: the open page still holds it */ }
}

type Step = { at: "loading" | "form" | "waiting" | "refused" } | { at: "ready"; signIn: SignIn };

export default function ClassCode() {
  const t = useT();
  const [step, setStep] = useState<Step>({ at: "loading" });
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const ticket = useRef<string | null>(null);

  const check = useCallback(async () => {
    if (!ticket.current) return;
    try {
      const r = await schoolsApi.collectJoin(ticket.current);
      setError(null);
      if (r.sign_in) { keep(null); ticket.current = null; setStep({ at: "ready", signIn: r.sign_in }); }
      else if (r.status === "refused") { keep(null); ticket.current = null; setStep({ at: "refused" }); }
      // Collected on this ticket already: the sign-in was shown once and cannot be shown again.
      else if (r.status === "collected") { keep(null); ticket.current = null; setStep({ at: "form" }); setError(t("classCode.alreadyShown")); }
      else setStep({ at: "waiting" });
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) { keep(null); ticket.current = null; setStep({ at: "form" }); setError(t("classCode.expired")); }
      else { setStep({ at: "waiting" }); setError(t("classCode.offline")); }
    }
  }, [t]);

  useEffect(() => {
    ticket.current = kept();
    if (ticket.current) void check(); else setStep((s) => (s.at === "loading" ? { at: "form" } : s));
  }, [check]);
  useEffect(() => {
    if (step.at !== "waiting") return;
    const id = setInterval(() => { if (document.visibilityState === "visible") void check(); }, CHECK_EVERY);
    return () => clearInterval(id);
  }, [step.at, check]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      const r = await schoolsApi.join(code.trim(), name.trim());
      ticket.current = r.ticket;
      keep(r.ticket);
      await check();
    } catch (err) {
      setError(err instanceof ApiError
        ? err.status === 429 ? t("rasikh.pupil.tooMany") : err.status === 403 ? t("classCode.badCode") : err.status === 409 ? t("classCode.notOpen") : t("classCode.badName")
        : t("classCode.offline"));
    } finally { setBusy(false); }
  }

  if (step.at === "loading") return <Shell title={t("classCode.title")}><p>{t("common.loading")}</p></Shell>;
  if (step.at === "ready") {
    return (
      <Shell title={t("classCode.readyTitle", { name: step.signIn.display_name })}>
        <p>{t("classCode.readyIntro")}</p>
        <dl className="grid gap-4 rounded-lg border-2 border-primary p-5">
          <div><dt className="text-sm text-muted-foreground">{t("rasikh.pupil.username")}</dt><dd className="font-mono text-2xl text-heading"><bdi dir="ltr" className="select-all">{step.signIn.username}</bdi></dd></div>
          <div><dt className="text-sm text-muted-foreground">{t("rasikh.pupil.secret")}</dt><dd className="font-mono text-2xl text-heading"><bdi dir="ltr" className="select-all">{step.signIn.secret}</bdi></dd></div>
        </dl>
        <p className="text-sm text-muted-foreground">{t("classCode.parentFirst")}</p>
        <a href="/pupil-sign-in" className="inline-flex min-h-11 w-fit items-center rounded-full bg-primary px-6 font-semibold text-primary-foreground">{t("classCode.goSignIn")}</a>
      </Shell>
    );
  }
  if (step.at === "waiting") {
    return (
      <Shell title={t("classCode.waitingTitle")}>
        <p role="status">{t("classCode.waiting")}</p>
        <ErrorNote message={error} />
        <Button onClick={() => void check()}>{t("classCode.checkNow")}</Button>
      </Shell>
    );
  }
  if (step.at === "refused") {
    return (
      <Shell title={t("classCode.refusedTitle")}>
        <p>{t("classCode.refused")}</p>
        <Button onClick={() => setStep({ at: "form" })}>{t("classCode.again")}</Button>
      </Shell>
    );
  }
  return (
    <Shell title={t("classCode.title")}>
      <p className="text-muted-foreground">{t("classCode.intro")}</p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label={t("classCode.code")} dir="ltr" autoComplete="off" autoCapitalize="characters" spellCheck={false} required minLength={4} maxLength={16} value={code} onChange={(e) => setCode(e.target.value)} />
        <Field label={t("classCode.name")} hint={t("classCode.nameHint")} dir="auto" autoComplete="off" required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
        <ErrorNote message={error} />
        <Button disabled={busy}>{busy ? t("classCode.joining") : t("classCode.join")}</Button>
      </form>
      <a href="/pupil-sign-in" className="inline-flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline">{t("classCode.haveSignIn")}</a>
    </Shell>
  );
}
