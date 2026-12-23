"use client";

// A school's video providers (Rasikh 2031, B8). The school administrator connects a provider by
// naming the entry in the server's secret store, never by typing a secret here, and records the
// data terms and where the provider keeps data. A teacher says which account they host from.

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { meetingsApi, type Connection } from "@/lib/meetings";
import { schoolsApi } from "@/lib/schools";

export default function SchoolLive({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const [rows, setRows] = useState<Connection[] | null>(null);
  const [admin, setAdmin] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => meetingsApi.connections(org).then(setRows, () => setError(t("rasikh.notFound"))), [org, t]);
  useEffect(() => {
    void load();
    schoolsApi.me().then((me) => setAdmin(me.memberships.some((m) => m.organisation_id === org && m.role === "school_admin")), () => setAdmin(false));
  }, [load, org]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead back={{ href: "/app/school", label: t("school.backToSchool") }} title={t("live.connections.title")} intro={t("live.connections.intro")} />
      <ErrorNote message={error} />
      {rows?.map((c) => <ProviderCard key={c.provider} org={org} c={c} admin={admin} onDone={load} />)}
    </div>
  );
}

function ProviderCard({ org, c, admin, onDone }: { org: string; c: Connection; admin: boolean; onDone: () => Promise<void> }) {
  const t = useT();
  const [ref, setRef] = useState("");
  const [terms, setTerms] = useState(c.processor_terms ?? "");
  const [region, setRegion] = useState(c.data_region ?? "");
  const [account, setAccount] = useState("");
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  async function run(action: () => Promise<unknown>, said: string) {
    setError(null);
    setStatus("");
    try { await action(); setStatus(said); await onDone(); } catch (e) { setError(e instanceof ApiError ? e.message : t("live.failed")); }
  }
  const manual = c.provider === "manual";
  return (
    <Card>
      <h2 className="text-xl font-semibold text-heading">{t(`live.provider.${c.provider}`)}</h2>
      <p className="mt-1 text-sm text-muted-foreground">
        {manual ? t("live.connections.manual") : c.connected ? t("live.connections.on", { terms: c.processor_terms ?? "", region: c.data_region ?? "" }) : t("live.connections.off")}
      </p>
      {!manual && admin && (
        <div className="mt-3 flex flex-wrap gap-2">
          <Btn tone="outline" aria-expanded={open} onClick={() => setOpen(!open)}>{t(c.connected ? "live.connections.change" : "live.connections.connect")}</Btn>
          {c.connected && <Btn tone="quiet" onClick={() => run(() => meetingsApi.disconnect(org, c.provider), t("live.connections.disconnected"))}>{t("live.connections.disconnect")}</Btn>}
        </div>
      )}
      {open && (
        <form className="mt-3 flex flex-col gap-3" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(() => meetingsApi.connect(org, c.provider, { credential_ref: ref.trim(), processor_terms: terms, data_region: region }), t("live.connections.saved")); }}>
          <Field label={t("live.connections.ref")} required dir="ltr" pattern="[A-Z][A-Z0-9_]{2,47}" maxLength={48} placeholder="ZOOM_SCHOOL_1" value={ref} onChange={(e) => setRef(e.target.value.toUpperCase())} />
          <p className="-mt-2 text-sm text-muted-foreground">{t("live.connections.refHint")}</p>
          <Field label={t("live.connections.terms")} required minLength={5} maxLength={300} value={terms} onChange={(e) => setTerms(e.target.value)} />
          <Field label={t("live.connections.region")} required minLength={2} maxLength={60} value={region} onChange={(e) => setRegion(e.target.value)} />
          <Btn type="submit" className="self-start">{t("live.connections.save")}</Btn>
        </form>
      )}
      {!manual && c.connected && (
        <form className="mt-4 flex flex-wrap items-end gap-3 border-t border-hairline pt-4" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(() => meetingsApi.hostAccount(org, c.provider, account.trim()), t("live.connections.accountSaved")); }}>
          <div className="min-w-60 flex-1"><Field label={t("live.connections.account")} dir="ltr" required minLength={3} maxLength={200} value={account} onChange={(e) => setAccount(e.target.value)} /></div>
          <Btn type="submit" tone="outline">{t("live.connections.accountSave")}</Btn>
        </form>
      )}
      <ErrorNote message={error} />
      {status && <p role="status" className="mt-2 text-sm">{status}</p>}
    </Card>
  );
}
