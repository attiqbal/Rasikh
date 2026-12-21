"use client";

// B4: the step after a staff password or school-account sign-in, when a second factor is due.
// Either enter an authenticator code (or a recovery code), or set an authenticator up first and
// save the recovery codes, shown once. Built on B12 primitives.

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { PasskeyStep } from "@/components/b4/passkeys";
import { qrPath } from "@/lib/qr";

export type Challenge = { mfa: "verify" | "enrol"; challenge: string; expires_at: string; passkey?: boolean };
type SignedIn = { csrf_token: string; recovery_codes?: string[] };

export function isChallenge(r: unknown): r is Challenge {
  return typeof r === "object" && r !== null && "challenge" in r && "mfa" in r;
}

export function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const t = useT();
  return (
    <section aria-labelledby="b4-codes" className="flex flex-col gap-3">
      <h2 id="b4-codes" className="text-xl font-semibold">{t("b4.codesTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b4.codesBody")}</p>
      <ul dir="ltr" className="grid grid-cols-2 gap-2 font-mono text-base">
        {codes.map((c) => <li key={c}>{c}</li>)}
      </ul>
      <div className="flex flex-wrap gap-3">
        <Btn tone="outline" onClick={() => window.print()}>{t("b4.print")}</Btn>
        <Btn onClick={onDone}>{t("b4.codesSaved")}</Btn>
      </div>
    </section>
  );
}

export function SetupKey({ secret, uri }: { secret: string; uri: string }) {
  const t = useT();
  let qr: { size: number; d: string } | null = null;
  try { qr = qrPath(uri); } catch { qr = null; } // a very long sign-in email: the link and key still work
  return (
    <div className="flex flex-col gap-2">
      <a href={uri} className="inline-flex min-h-11 items-center font-semibold text-primary underline">
        {t("b4.enrolOpen")}
      </a>
      {qr && (
        <>
          <p className="text-sm">{t("b4.enrolScan")}</p>
          <svg role="img" aria-label={t("b4.enrolQr")} viewBox={`0 0 ${qr.size} ${qr.size}`}
            className="size-48 rounded-sm bg-white" shapeRendering="crispEdges">
            <path d={qr.d} fill="#000" />
          </svg>
        </>
      )}
      <p className="text-sm">{t("b4.enrolKey")}</p>
      <code dir="ltr" className="break-all rounded-sm border border-border p-3 text-base">
        {secret.match(/.{1,4}/g)?.join(" ")}
      </code>
    </div>
  );
}

export function SecondStep({ challenge, onSignedIn }: { challenge: Challenge; onSignedIn: (csrf: string) => void }) {
  const t = useT();
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [setup, setSetup] = useState<{ secret: string; otpauth_uri: string } | null>(null);
  const [saved, setSaved] = useState<{ csrf: string; codes: string[] } | null>(null);

  function fail(err: unknown) {
    setError(err instanceof ApiError && err.status === 400 ? t("b4.expired") : t("b4.wrongCode"));
    setBusy(false);
  }

  async function start() {
    setBusy(true);
    setError(null);
    try {
      setSetup(await post<{ secret: string; otpauth_uri: string }>("/auth/mfa/enrol/start", { challenge: challenge.challenge }));
    } catch (err) {
      fail(err);
    }
    setBusy(false);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (challenge.mfa === "verify") {
        const r = await post<SignedIn>("/auth/mfa/verify", { challenge: challenge.challenge, code });
        onSignedIn(r.csrf_token);
      } else {
        const r = await post<SignedIn>("/auth/mfa/enrol/confirm", { challenge: challenge.challenge, code });
        setSaved({ csrf: r.csrf_token, codes: r.recovery_codes ?? [] });
      }
    } catch (err) {
      fail(err);
    }
  }

  if (saved) return <RecoveryCodes codes={saved.codes} onDone={() => onSignedIn(saved.csrf)} />;

  const enrol = challenge.mfa === "enrol";
  return (
    <section aria-labelledby="b4-step" className="flex flex-col gap-4">
      <h2 id="b4-step" className="text-xl font-semibold">{enrol ? t("b4.enrolTitle") : t("b4.verifyTitle")}</h2>
      <p className="text-sm text-muted-foreground">{enrol ? t("b4.enrolBody") : t("b4.verifyBody")}</p>
      {enrol && !setup && (
        <Btn disabled={busy} onClick={start}>{t("b4.enrolStart")}</Btn>
      )}
      {((enrol && !setup) || (!enrol && challenge.passkey)) && (
        <PasskeyStep
          challenge={challenge.challenge}
          enrol={enrol}
          onSignedIn={onSignedIn}
          onCodes={(csrf, codes) => setSaved({ csrf, codes })}
        />
      )}
      {enrol && setup && <SetupKey secret={setup.secret} uri={setup.otpauth_uri} />}
      {(!enrol || setup) && (
        <form onSubmit={submit} className="flex flex-col gap-4">
          <Field
            label={enrol ? t("b4.enrolConfirm") : t("b4.code")}
            inputMode={enrol ? "numeric" : "text"}
            autoComplete="one-time-code"
            dir="ltr"
            required
            autoFocus
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <ErrorNote message={error} />
          <Btn type="submit" disabled={busy}>{busy ? t("b4.checking") : t("b4.verify")}</Btn>
        </form>
      )}
      {!enrol || setup ? null : <ErrorNote message={error} />}
    </section>
  );
}
