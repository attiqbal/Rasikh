"use client";

// B4, school admins: connect the school's Microsoft or Google tenant for staff sign-in, clear a
// colleague's lost authenticator, and import classes, teachers, pupils and guardians from a
// OneRoster 1.2 CSV zip (preview first, then apply). The server checks the admin role on every
// call; anyone else gets 404.

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ApiError, api, csrf, get, put } from "@/lib/api";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";

type Connection = { id: string; provider: "microsoft" | "google"; tenant: string };
type Run = {
  id: string;
  status: string;
  counts: Record<string, number | Record<string, number>>;
  issues: { file: string; row: number; code: string }[];
};
type Slip = { pupil_id: string; display_name: string; username: string; secret: string };
type Applied = { counts: Record<string, number>; sign_ins: Slip[] };

const S = "/schools/orgs";

export default function SchoolSignIn() {
  const t = useT();
  const { org } = useParams<{ org: string }>();
  useTabTitle(t("b4.adminTitle"));
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b4.adminTitle")}</h1>
      <Connections org={org} />
      <ResetAuthenticator org={org} />
      <RosterImport org={org} />
    </div>
  );
}

function errorText(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback;
}

function Connections({ org }: { org: string }) {
  const t = useT();
  const [list, setList] = useState<Connection[]>([]);
  const [provider, setProvider] = useState<"microsoft" | "google">("microsoft");
  const [tenant, setTenant] = useState("");
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(
    () => get<{ connections: Connection[] }>(`${S}/${org}/sso-connections`).then((r) => setList(r.connections)),
    [org],
  );
  useEffect(() => { load().catch((e) => setError(errorText(e, t("b4.ssoFailed")))); }, [load, t]);
  async function add(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try { await put(`${S}/${org}/sso-connections`, { provider, tenant }); setTenant(""); await load(); }
    catch (err) { setError(errorText(err, t("b4.ssoFailed"))); }
  }
  return (
    <Surface className="flex flex-col gap-4 p-5">
      <h2 className="text-2xl font-semibold text-heading">{t("b4.connectionsTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b4.connectionsBody")}</p>
      {list.length === 0 && <p className="text-sm">{t("b4.noConnections")}</p>}
      <ul className="flex flex-col gap-2">
        {list.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center justify-between gap-3">
            <span>{c.provider === "microsoft" ? t("b4.providerMicrosoft") : t("b4.providerGoogle")} <span dir="ltr">{c.tenant}</span></span>
            <Btn tone="danger" onClick={async () => { await api("DELETE", `${S}/${org}/sso-connections/${c.id}`); await load(); }}>
              {t("b4.disconnect")}
            </Btn>
          </li>
        ))}
      </ul>
      <form onSubmit={add} className="flex flex-col gap-3">
        <fieldset className="flex flex-wrap gap-4">
          <legend className="mb-1.5 text-sm font-medium text-heading">{t("b4.provider")}</legend>
          {(["microsoft", "google"] as const).map((p) => (
            <label key={p} className="inline-flex min-h-11 items-center gap-2">
              <input type="radio" name="provider" checked={provider === p} onChange={() => setProvider(p)} />
              {p === "microsoft" ? t("b4.providerMicrosoft") : t("b4.providerGoogle")}
            </label>
          ))}
        </fieldset>
        <Field label={provider === "microsoft" ? t("b4.tenantMicrosoft") : t("b4.tenantGoogle")} dir="ltr" required value={tenant} onChange={(e) => setTenant(e.target.value)} />
        <ErrorNote message={error} />
        <Btn type="submit">{t("b4.connect")}</Btn>
      </form>
    </Surface>
  );
}

function ResetAuthenticator({ org }: { org: string }) {
  const t = useT();
  const [email, setEmail] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  async function reset(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNote(null);
    try { await api("POST", `${S}/${org}/staff-mfa-reset`, { body: { email } }); setNote(t("b4.resetDone")); setEmail(""); }
    catch (err) { setError(errorText(err, t("b4.ssoFailed"))); }
  }
  return (
    <Surface className="flex flex-col gap-3 p-5">
      <h2 className="text-2xl font-semibold text-heading">{t("b4.resetTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b4.resetBody")}</p>
      <form onSubmit={reset} className="flex flex-col gap-3">
        <Field label={t("auth.email")} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <ErrorNote message={error} />
        {note && <p role="status" className="text-sm">{note}</p>}
        <Btn type="submit" tone="outline">{t("b4.resetFor", { email: email || "…" })}</Btn>
      </form>
    </Surface>
  );
}

async function upload(org: string, file: File, year: string, school?: string) {
  const q = new URLSearchParams({ year, ...(school ? { school } : {}) });
  const r = await fetch(`/api/v1${S}/${org}/roster-imports?${q}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/zip", "X-CSRF-Token": csrf.get() ?? "" },
    body: file,
  });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError(r.status, body.detail);
  return body as Run & { choose_school?: { sourced_id: string; name: string }[] };
}

function RosterImport({ org }: { org: string }) {
  const t = useT();
  const [file, setFile] = useState<File | null>(null);
  const [year, setYear] = useState("2026-2027");
  const [schools, setSchools] = useState<{ sourced_id: string; name: string }[] | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [applied, setApplied] = useState<Applied | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function preview(school?: string) {
    if (!file) return;
    setBusy(true);
    setError(null);
    setApplied(null);
    try {
      const r = await upload(org, file, year, school);
      if (r.choose_school) { setSchools(r.choose_school); setRun(null); }
      else { setSchools(null); setRun(r); }
    } catch (e) { setError(errorText(e, t("b4.ssoFailed"))); }
    setBusy(false);
  }

  async function apply() {
    if (!run) return;
    setBusy(true);
    setError(null);
    try { setApplied(await api<Applied>("POST", `${S}/${org}/roster-imports/${run.id}/apply`)); setRun(null); }
    catch (e) { setError(errorText(e, t("b4.ssoFailed"))); }
    setBusy(false);
  }

  const n = (k: string) => (typeof run?.counts[k] === "number" ? (run.counts[k] as number) : 0);
  const skipped = run?.counts.skipped_roles as Record<string, number> | undefined;
  const blocked = run?.issues.some((i) => i.code === "real_pupils_not_enabled");

  return (
    <Surface className="flex flex-col gap-4 p-5">
      <h2 className="text-2xl font-semibold text-heading">{t("b4.importTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b4.importBody")}</p>
      <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); preview(); }}>
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("b4.importFile")}</span>
          <input type="file" accept=".zip,application/zip" required onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="min-h-12 w-full max-w-full" />
        </label>
        <Field label={t("b4.year")} dir="ltr" pattern="\d{4}-\d{4}" required value={year} onChange={(e) => setYear(e.target.value)} />
        <Btn type="submit" disabled={busy || !file}>{t("b4.preview")}</Btn>
      </form>
      {schools && (
        <div className="flex flex-col gap-2">
          <p>{t("b4.chooseSchool")}</p>
          {schools.map((s) => <Btn key={s.sourced_id} tone="outline" onClick={() => preview(s.sourced_id)}>{s.name || s.sourced_id}</Btn>)}
        </div>
      )}
      {run && (
        <section aria-labelledby="b4-preview" className="flex flex-col gap-2">
          <h3 id="b4-preview" className="text-xl font-semibold">{t("b4.previewTitle")}</h3>
          <ul className="flex flex-col gap-1">
            <li>{t("b4.countClasses", { n: n("classes") })}</li>
            <li>{t("b4.countTeachers", { n: n("teachers") })}</li>
            <li>{t("b4.countPupils", { n: n("pupils") })}</li>
            <li>{t("b4.countGuardians", { n: n("guardian_links") })}</li>
            <li>{t("b4.alreadyImported", { n: n("class_already_imported") + n("pupil_already_imported") + n("teacher_already_imported") })}</li>
            <li>{t("b4.problems", { n: run.issues.length })}</li>
          </ul>
          {skipped && Object.keys(skipped).length > 0 && (
            <p className="text-sm">{t("b4.skippedRoles", { roles: Object.entries(skipped).map(([r, c]) => `${r} (${c})`).join(", ") })}</p>
          )}
          {blocked && <p role="alert" className="text-sm text-danger">{t("b4.realPupilsOff")}</p>}
          <ul dir="ltr" className="flex max-h-48 flex-col gap-1 overflow-auto text-sm text-muted-foreground">
            {run.issues.filter((i) => i.code !== "real_pupils_not_enabled").map((i, k) => (
              <li key={k}>{t("b4.problem", { file: i.file, row: i.row, code: i.code })}</li>
            ))}
          </ul>
          <Btn disabled={busy || blocked} onClick={apply}>{busy ? t("b4.applying") : t("b4.apply")}</Btn>
        </section>
      )}
      {applied && (
        <section aria-labelledby="b4-slips" className="flex flex-col gap-3">
          <p role="status">{t("b4.applied")}</p>
          {applied.sign_ins.length > 0 && (
            <>
              <h3 id="b4-slips" className="text-xl font-semibold">{t("b4.slipsTitle")}</h3>
              <p className="text-sm">{t("b4.slipsBody")}</p>
              <table className="w-full text-start text-sm">
                <thead>
                  <tr><th scope="col" className="text-start">{t("b4.slipName")}</th><th scope="col" className="text-start">{t("b4.slipUsername")}</th><th scope="col" className="text-start">{t("b4.slipSecret")}</th></tr>
                </thead>
                <tbody>
                  {applied.sign_ins.map((s) => (
                    <tr key={s.pupil_id}><td>{s.display_name}</td><td dir="ltr" className="font-mono">{s.username}</td><td dir="ltr" className="font-mono">{s.secret}</td></tr>
                  ))}
                </tbody>
              </table>
              <Btn tone="outline" onClick={() => window.print()}>{t("b4.print")}</Btn>
            </>
          )}
        </section>
      )}
      <ErrorNote message={error} />
    </Surface>
  );
}
