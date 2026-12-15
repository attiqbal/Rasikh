"use client";

// B4: the authenticator and school-account part of "Sign-in and security". Shown to everyone;
// staff whose school requires a second factor see that it is required.

import { useCallback, useEffect, useState } from "react";
import { ApiError, api, get, post } from "@/lib/api";
import { ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { RecoveryCodes, SetupKey } from "@/components/b4/second-step";
import { PasskeyCard } from "@/components/b4/passkeys";

type Security = {
  authenticator: boolean;
  since: string | null;
  recovery_codes_left: number;
  required: boolean;
  password_sign_in: boolean;
  passkeys?: boolean;
  school_accounts: { id: string; provider: "microsoft" | "google" | "national_id"; tenant: string }[];
};
type Providers = { microsoft: boolean; google: boolean; national_id?: boolean };

export function StaffSecurity() {
  const t = useT();
  const locale = useLocale();
  const [sec, setSec] = useState<Security | null>(null);
  const [providers, setProviders] = useState<Providers>({ microsoft: false, google: false });
  const [error, setError] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [setup, setSetup] = useState<{ secret: string; otpauth_uri: string } | null>(null);
  const [newCode, setNewCode] = useState("");
  const [codes, setCodes] = useState<string[] | null>(null);

  const load = useCallback(() => get<Security>("/me/security").then(setSec).catch(() => setSec(null)), []);
  useEffect(() => {
    load();
    get<Providers>("/auth/sso").then(setProviders).catch(() => undefined);
  }, [load]);

  async function run(fn: () => Promise<void>) {
    setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError && e.status === 401 ? t("b4.wrongCode") : e instanceof ApiError ? e.message : t("b4.wrongCode")); }
  }

  if (!sec) return null;
  if (codes) return <Surface className="p-5"><RecoveryCodes codes={codes} onDone={() => { setCodes(null); load(); }} /></Surface>;
  const date = sec.since ? new Date(sec.since).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB") : "";

  return (
    <>
      <Surface className="flex flex-col gap-4 p-5">
        <h2 className="text-xl font-semibold text-heading">{sec.authenticator ? t("b4.authenticatorOn", { date }) : t("b4.authenticatorOff")}</h2>
        {sec.required && <p className="text-sm">{t("b4.required")}</p>}
        {!sec.password_sign_in && <p className="text-sm">{t("b4.passwordOff")}</p>}
        {sec.authenticator && <p className="text-sm text-muted-foreground">{t("b4.codesLeft", { n: sec.recovery_codes_left })}</p>}
        {!setup && (
          <div className="flex flex-col gap-3">
            {sec.authenticator && (
              <Field label={t("b4.currentCode")} dir="ltr" autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value)} />
            )}
            <div className="flex flex-wrap gap-3">
              <Btn onClick={() => run(async () => setSetup(await post("/me/mfa/start", { code: code || null })))}>
                {sec.authenticator ? t("b4.moveAuthenticator") : t("b4.addAuthenticator")}
              </Btn>
              {sec.authenticator && (
                <Btn tone="outline" onClick={() => run(async () => setCodes((await post<{ recovery_codes: string[] }>("/me/mfa/recovery-codes", { code })).recovery_codes))}>
                  {t("b4.newCodes")}
                </Btn>
              )}
              {sec.authenticator && !sec.required && (
                <Btn tone="danger" onClick={() => run(async () => { await post("/me/mfa/remove", { code }); setCode(""); await load(); })}>
                  {t("b4.remove")}
                </Btn>
              )}
            </div>
          </div>
        )}
        {setup && (
          <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); run(async () => setCodes((await post<{ recovery_codes: string[] }>("/me/mfa/confirm", { code: newCode })).recovery_codes)); }}>
            <SetupKey secret={setup.secret} uri={setup.otpauth_uri} />
            <Field label={t("b4.enrolConfirm")} dir="ltr" inputMode="numeric" autoComplete="one-time-code" required value={newCode} onChange={(e) => setNewCode(e.target.value)} />
            <Btn type="submit">{t("b4.verify")}</Btn>
          </form>
        )}
        <ErrorNote message={error} />
      </Surface>
      <PasskeyCard needsCode={sec.authenticator} />
      {(providers.microsoft || providers.google || providers.national_id || sec.school_accounts.length > 0) && (
        <Surface className="flex flex-col gap-3 p-5">
          <h2 className="text-xl font-semibold text-heading">{t("b4.schoolAccounts")}</h2>
          {sec.school_accounts.length === 0 && <p className="text-sm text-muted-foreground">{t("b4.noSchoolAccounts")}</p>}
          <ul className="flex flex-col gap-2">
            {sec.school_accounts.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-3">
                {a.provider === "national_id" ? (
                  <span>{t("b4.providerNationalId")}</span>
                ) : (
                  <span>{a.provider === "microsoft" ? t("b4.providerMicrosoft") : t("b4.providerGoogle")} <span dir="ltr">({a.tenant})</span></span>
                )}
                <Btn tone="outline" onClick={() => run(async () => { await api("DELETE", `/me/sso-links/${a.id}`); await load(); })}>{t("b4.unlink")}</Btn>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-3">
            {providers.microsoft && (
              <Btn tone="outline" onClick={() => run(async () => { window.location.href = (await post<{ url: string }>("/me/sso-links/microsoft/start")).url; })}>{t("b4.linkMicrosoft")}</Btn>
            )}
            {providers.google && (
              <Btn tone="outline" onClick={() => run(async () => { window.location.href = (await post<{ url: string }>("/me/sso-links/google/start")).url; })}>{t("b4.linkGoogle")}</Btn>
            )}
            {providers.national_id && (
              <Btn tone="outline" onClick={() => run(async () => { window.location.href = (await post<{ url: string }>("/me/national-id/start")).url; })}>{t("b4.linkNationalId")}</Btn>
            )}
          </div>
        </Surface>
      )}
    </>
  );
}
