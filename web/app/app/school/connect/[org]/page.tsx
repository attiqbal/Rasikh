"use client";

// A school's connections to other systems (Rasikh 2031, B10): opening Rasikh from the school's own
// LMS (LTI 1.3), and software agents that may read non-personal data with a key shown once.

import { use, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Tick } from "@/components/ui/page";
import { SwitchedOff, useBadgeDate } from "@/components/badges";
import { useLocale, useT } from "@/components/i18n-provider";
import { b10Api, type Agent, type Platform } from "@/lib/b10";
import { useLoad } from "@/lib/use-load";

const SCOPES = [["standards:read", "standards"], ["classes:read", "classes"]] as const;

export default function Connect({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  return (
    <div className="flex flex-col gap-8">
      <PageHead back={{ href: "/app/school", label: t("school.backToSchool") }} title={t("connect.title")} intro={t("connect.intro")} />
      <Lms org={org} />
      <Agents org={org} />
    </div>
  );
}

function Lms({ org }: { org: string }) {
  const t = useT();
  const { data, error, act } = useLoad(() => b10Api.platforms(org), [org]);
  const blank = { name: "", issuer: "", client_id: "", deployments: "", auth_login_url: "", jwks_url: "" };
  const [f, setF] = useState(blank);
  const set = (k: keyof typeof blank) => ({ value: f[k], onChange: (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value }) });
  async function add(e: FormEvent) {
    e.preventDefault();
    const { deployments, ...rest } = f;
    if (await act(() => b10Api.addPlatform(org, { ...rest, deployment_ids: deployments.split(/[\s,،]+/).filter(Boolean) }))) setF(blank);
  }
  return (
    <section aria-labelledby="lms" className="flex flex-col gap-4">
      <h2 id="lms" className="text-2xl font-semibold text-heading">{t("connect.lms.title")}</h2>
      <p className="max-w-prose text-muted-foreground">{t("connect.lms.intro")}</p>
      <ErrorNote message={error} />
      {data && !data.enabled && <SwitchedOff org={org} />}
      {data?.platforms.map((p) => <PlatformCard key={p.id} p={p} onDisable={() => act(() => b10Api.disablePlatform(p.id))} />)}
      {data?.enabled && (
        <>
          <Card>
            <h3 className="font-semibold text-heading">{t("connect.lms.give")}</h3>
            <dl className="mt-2 flex flex-col gap-2 text-sm">
              {([["login", data.tool.login_initiation_url], ["redirect", data.tool.redirect_uri], ["target", data.tool.target_link_uri], ["keys", data.tool.jwks_url]] as const).map(([k, v]) => (
                <div key={k}><dt className="text-muted-foreground">{t(`connect.lms.${k}`)}</dt><dd dir="ltr" className="break-all font-mono text-start">{v}</dd></div>
              ))}
            </dl>
          </Card>
          <Card>
            <form onSubmit={add} className="flex flex-col gap-4">
              <h3 className="font-semibold text-heading">{t("connect.lms.add")}</h3>
              <Field label={t("connect.lms.name")} required maxLength={80} {...set("name")} />
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label={t("connect.lms.issuer")} type="url" dir="ltr" required maxLength={255} placeholder="https://" {...set("issuer")} />
                <Field label={t("connect.lms.client")} dir="ltr" required maxLength={255} {...set("client_id")} />
                <Field label={t("connect.lms.auth")} type="url" dir="ltr" required maxLength={500} placeholder="https://" {...set("auth_login_url")} />
                <Field label={t("connect.lms.jwks")} type="url" dir="ltr" required maxLength={500} placeholder="https://" {...set("jwks_url")} />
              </div>
              <Field label={t("connect.lms.deployments")} dir="ltr" required {...set("deployments")} />
              <Btn type="submit" className="self-start">{t("connect.lms.save")}</Btn>
            </form>
          </Card>
        </>
      )}
    </section>
  );
}

function PlatformCard({ p, onDisable }: { p: Platform; onDisable: () => Promise<boolean> }) {
  const t = useT();
  const links = useLoad(() => b10Api.links(p.id), [p.id]);
  const [sure, setSure] = useState(false);
  const live = p.status === "active";
  return (
    <Card>
      <h3 className="font-semibold text-heading">{p.name}</h3>
      <p className="text-sm text-muted-foreground"><bdi dir="ltr">{p.issuer}</bdi> · {t(live ? "connect.lms.on" : "connect.lms.offNow")}</p>
      {live && (links.data?.links.length ?? 0) > 0 && (
        <details className="mt-2">
          <summary className="min-h-11 cursor-pointer py-2 underline">{t("connect.lms.people", { n: links.data!.links.length })}</summary>
          <ul>{links.data!.links.map((l) => <li key={l.id} className="flex min-h-11 items-center gap-3"><bdi dir="ltr" className="font-mono text-sm">{l.subject}</bdi><button type="button" className="min-h-11 text-sm underline" onClick={() => links.act(() => b10Api.unlink(l.id))}>{t("connect.lms.unlink")}</button></li>)}</ul>
        </details>
      )}
      {live && <div className="mt-2">{sure ? <Btn tone="danger" onClick={onDisable}>{t("connect.lms.stopSure")}</Btn> : <Btn tone="quiet" onClick={() => setSure(true)}>{t("connect.lms.stop")}</Btn>}</div>}
      <ErrorNote message={links.error} />
    </Card>
  );
}

function Agents({ org }: { org: string }) {
  const t = useT();
  const { data, error, act } = useLoad(() => b10Api.agents(org), [org]);
  const [name, setName] = useState("");
  const [purpose, setPurpose] = useState("");
  const [scopes, setScopes] = useState<string[]>([]);
  const [token, setToken] = useState<string | null>(null);
  async function add(e: FormEvent) {
    e.preventDefault();
    setToken(null);
    if (await act(async () => { setToken((await b10Api.addAgent(org, { name, purpose, scopes })).token); })) { setName(""); setPurpose(""); setScopes([]); }
  }
  return (
    <section aria-labelledby="agents" className="flex flex-col gap-4">
      <h2 id="agents" className="text-2xl font-semibold text-heading">{t("connect.agents.title")}</h2>
      <p className="max-w-prose text-muted-foreground">{t("connect.agents.intro")}</p>
      <ErrorNote message={error} />
      {data && !data.enabled && <SwitchedOff org={org} />}
      {token && (
        <Card>
          <p role="status" className="font-semibold text-heading">{t("connect.agents.once")}</p>
          <p dir="ltr" className="mt-2 break-all rounded-sm bg-background p-3 text-start font-mono text-sm">{token}</p>
          <Btn tone="outline" className="mt-3" onClick={() => setToken(null)}>{t("connect.agents.copied")}</Btn>
        </Card>
      )}
      {data?.agents.map((a) => <AgentCard key={a.id} a={a} onRevoke={() => act(() => b10Api.revokeAgent(a.id))} />)}
      {data?.enabled && (
        <Card>
          <form onSubmit={add} className="flex flex-col gap-4">
            <h3 className="font-semibold text-heading">{t("connect.agents.add")}</h3>
            <Field label={t("connect.agents.name")} required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
            <Field label={t("connect.agents.purpose")} required maxLength={300} value={purpose} onChange={(e) => setPurpose(e.target.value)} />
            <fieldset>
              <legend className="mb-1 text-sm font-medium text-heading">{t("connect.agents.may")}</legend>
              {SCOPES.map(([s, key]) => <Tick key={s} label={t(`connect.agents.scope.${key}`)} checked={scopes.includes(s)} onChange={(v) => setScopes(v ? [...scopes, s] : scopes.filter((x) => x !== s))} />)}
            </fieldset>
            <Btn type="submit" className="self-start" disabled={scopes.length === 0}>{t("connect.agents.save")}</Btn>
          </form>
        </Card>
      )}
    </section>
  );
}

function AgentCard({ a, onRevoke }: { a: Agent; onRevoke: () => Promise<boolean> }) {
  const t = useT();
  const locale = useLocale();
  const date = useBadgeDate();
  const [calls, setCalls] = useState<{ route: string; status: number; at: string }[] | null>(null);
  const live = !a.revoked_at && new Date(a.expires_at) > new Date();
  return (
    <Card>
      <h3 className="font-semibold text-heading">{a.name}</h3>
      <p>{a.purpose}</p>
      <p className="text-sm text-muted-foreground">{t(live ? "connect.agents.until" : "connect.agents.ended", { date: date(a.revoked_at ?? a.expires_at) })}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Btn tone="outline" aria-expanded={!!calls} onClick={async () => setCalls(calls ? null : (await b10Api.agentCalls(a.id).catch(() => ({ calls: [] }))).calls)}>{t("connect.agents.log")}</Btn>
        {live && <Btn tone="quiet" onClick={onRevoke}>{t("connect.agents.stop")}</Btn>}
      </div>
      {calls && (calls.length === 0 ? <p className="mt-2 text-muted-foreground">{t("connect.agents.noCalls")}</p> : (
        <ul className="mt-2 max-h-60 overflow-y-auto text-sm" tabIndex={0} aria-label={t("connect.agents.log")}>{calls.map((c, i) => <li key={i}><bdi dir="ltr" className="font-mono">{c.route}</bdi> · {new Date(c.at).toLocaleString(locale === "ar" ? "ar-QA" : "en-GB")} · {t(c.status < 400 ? "connect.agents.allowed" : "connect.agents.refused")}</li>)}</ul>
      ))}
    </Card>
  );
}
