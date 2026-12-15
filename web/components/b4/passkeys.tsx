"use client";

// B4 part 2: passkeys. Sign in with Face ID, a fingerprint or the device PIN; nothing to type and
// nothing that can be phished. Built on B12 primitives.

import { useCallback, useEffect, useState } from "react";
import { KeyRound } from "lucide-react";
import { ApiError, api, get, post } from "@/lib/api";
import { createPasskey, passkeysSupported, signWithPasskey } from "@/lib/passkeys";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { ErrorNote, Field } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";

type Ceremony = { ceremony: string; options: Record<string, unknown> };
type SignedIn = { csrf_token: string; recovery_codes?: string[] };

function useSupported(): boolean {
  const [ok, setOk] = useState(false);
  useEffect(() => setOk(passkeysSupported()), []);
  return ok;
}

function message(t: ReturnType<typeof useT>, err: unknown): string {
  if (err instanceof DOMException) return t("b4.passkeyCancelled");
  if (err instanceof ApiError && err.status === 400) return t("b4.expired");
  if (err instanceof ApiError && err.status === 403) return t("b4.passkeyOff");
  if (err instanceof ApiError && err.status === 422) return err.message;
  return t("b4.passkeyFailed");
}

/** "Sign in with a passkey" on the sign-in page. Hidden where the browser has no passkeys. */
export function PasskeySignIn({ onSignedIn }: { onSignedIn: (csrf: string) => void }) {
  const t = useT();
  const ok = useSupported();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!ok) return null;
  async function go() {
    setBusy(true);
    setError(null);
    try {
      const c = await post<Ceremony>("/auth/passkey/start");
      const credential = await signWithPasskey(c.options);
      onSignedIn((await post<SignedIn>("/auth/passkey/finish", { ceremony: c.ceremony, credential })).csrf_token);
    } catch (err) {
      setError(message(t, err));
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      <Btn tone="outline" disabled={busy} onClick={go}>
        <KeyRound aria-hidden className="size-5" />
        {busy ? t("b4.checking") : t("b4.passkeySignIn")}
      </Btn>
      <ErrorNote message={error} />
    </div>
  );
}

/** At the second step: a passkey instead of the code (verify), or set one up instead of an app (enrol). */
export function PasskeyStep({ challenge, enrol, onSignedIn, onCodes }: {
  challenge: string;
  enrol: boolean;
  onSignedIn: (csrf: string) => void;
  onCodes: (csrf: string, codes: string[]) => void;
}) {
  const t = useT();
  const ok = useSupported();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!ok) return null;
  async function go() {
    setBusy(true);
    setError(null);
    try {
      if (enrol) {
        const c = await post<Ceremony>("/auth/mfa/enrol/passkey/start", { challenge });
        const credential = await createPasskey(c.options);
        const r = await post<SignedIn>("/auth/mfa/enrol/passkey/finish", { challenge, ceremony: c.ceremony, credential, name: "" });
        onCodes(r.csrf_token, r.recovery_codes ?? []);
      } else {
        const c = await post<Ceremony>("/auth/mfa/passkey/start", { challenge });
        const credential = await signWithPasskey(c.options);
        onSignedIn((await post<SignedIn>("/auth/mfa/passkey/finish", { challenge, ceremony: c.ceremony, credential })).csrf_token);
      }
    } catch (err) {
      setError(message(t, err));
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      {enrol && <p className="text-sm text-muted-foreground">{t("b4.passkeyEnrolBody")}</p>}
      <Btn tone="outline" disabled={busy} onClick={go}>
        <KeyRound aria-hidden className="size-5" />
        {enrol ? t("b4.passkeyEnrol") : t("b4.passkeyVerify")}
      </Btn>
      <ErrorNote message={error} />
    </div>
  );
}

type Listing = { available: boolean; passkeys: { id: string; name: string; added_at: string; last_used_at: string | null; synced: boolean }[] };

/** Security page: your passkeys. Adding one needs your current code if you have an authenticator. */
export function PasskeyCard({ needsCode }: { needsCode: boolean }) {
  const t = useT();
  const locale = useLocale();
  const ok = useSupported();
  const [list, setList] = useState<Listing | null>(null);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const load = useCallback(() => get<Listing>("/me/passkeys").then(setList).catch(() => setList(null)), []);
  useEffect(() => { load(); }, [load]);
  if (!list || !list.available) return null;
  const day = (iso: string) => new Date(iso).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB");

  async function add(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const c = await post<Ceremony>("/me/passkeys/start", { code: code || null });
      const credential = await createPasskey(c.options);
      await post("/me/passkeys/finish", { ceremony: c.ceremony, credential, name });
      setName("");
      setCode("");
      setStatus(t("b4.passkeyAdded"));
      await load();
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 && !needsCode ? t("b4.passkeyFresh") : message(t, err));
    }
  }

  async function remove(id: string) {
    setError(null);
    try {
      await api("DELETE", `/me/passkeys/${id}`);
      setStatus(t("b4.passkeyRemoved"));
      await load();
    } catch (err) {
      setError(message(t, err));
    }
  }

  return (
    <Surface className="flex flex-col gap-4 p-5">
      <h2 className="text-xl font-semibold text-heading">{t("b4.passkeysTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b4.passkeysBody")}</p>
      {list.passkeys.length > 0 && (
        <ul className="flex flex-col gap-2">
          {list.passkeys.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center justify-between gap-3">
              <span>
                <span className="font-medium text-heading">{p.name}</span>{" "}
                <span className="text-sm text-muted-foreground">
                  {p.last_used_at ? t("b4.passkeyUsed", { date: day(p.last_used_at) }) : t("b4.passkeyAddedOn", { date: day(p.added_at) })}
                </span>
              </span>
              <Btn tone="danger" onClick={() => remove(p.id)} aria-label={t("b4.passkeyRemove", { name: p.name })}>{t("b4.remove")}</Btn>
            </li>
          ))}
        </ul>
      )}
      {ok ? (
        <form onSubmit={add} className="flex flex-col gap-3">
          <Field label={t("b4.passkeyName")} maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
          {needsCode && (
            <Field label={t("b4.currentCode")} dir="ltr" inputMode="numeric" autoComplete="one-time-code" required value={code} onChange={(e) => setCode(e.target.value)} />
          )}
          <Btn type="submit" className="self-start"><KeyRound aria-hidden className="size-5" />{t("b4.passkeyAdd")}</Btn>
        </form>
      ) : (
        <p className="text-sm">{t("b4.passkeyUnsupported")}</p>
      )}
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>
    </Surface>
  );
}
