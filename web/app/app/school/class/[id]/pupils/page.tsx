"use client";

// One class (Rasikh WS3): roster, sign-in resets, generated pupils, class codes and join
// requests, and (for school admins) the class's teachers. Sign-in secrets are shown once.

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, Field, useTabTitle } from "@/components/ui";
import { TextArea, Tick, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { schoolsApi, type ClassDetail, type SignIn } from "@/lib/schools";
import { gradeYear } from "@/lib/grade";

export default function ClassPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const when = useWhen();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [issued, setIssued] = useState<SignIn[]>([]);
  const [code, setCode] = useState<{ code: string; expires_at: string } | null>(null);
  useTabTitle(klass?.name);

  const load = useCallback(async () => {
    try { setKlass(await schoolsApi.klass(id)); }
    catch (e) { setError(e instanceof ApiError && e.status === 404 ? t("school.classNotFound") : t("school.loadFailed")); }
  }, [id, t]);
  useEffect(() => { void load(); }, [load]);

  async function run(action: () => Promise<void>) {
    setError(null);
    try { await action(); await load(); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); }
  }

  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <div>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{klass.name}</h1>
        <p className="mt-2 text-muted-foreground">{gradeYear(t, klass.grade, klass.academic_year)}</p>
        <Link href={`/app/school/class/${id}/learning`} className="mt-3 inline-flex min-h-11 items-center font-semibold text-primary underline">{t("rasikh.teacher.openLearning")}</Link>
      </div>
      <ErrorNote message={error} />

      {issued.length > 0 && (
        <Card className="border-2 border-primary">
          <h2 className="font-semibold text-heading">{t("school.signInsTitle")}</h2>
          <p className="mb-3 text-sm text-muted-foreground">{t("school.signInsOnce")}</p>
          <table className="w-full text-start text-sm">
            <thead><tr><th className="text-start">{t("school.pupil")}</th><th className="text-start">{t("school.username")}</th><th className="text-start">{t("school.secret")}</th></tr></thead>
            <tbody>
              {issued.map((s) => (
                <tr key={s.pupil_id}><td>{s.display_name}</td><td dir="ltr" className="font-mono">{s.username}</td><td dir="ltr" className="font-mono">{s.secret}</td></tr>
              ))}
            </tbody>
          </table>
          <Button variant="ghost" className="mt-4" onClick={() => setIssued([])}>{t("school.done")}</Button>
        </Card>
      )}

      <Card>
        <h2 className="mb-3 font-semibold text-heading">{t("school.pupils", { count: klass.pupils.length })}</h2>
        {klass.pupils.length === 0 && <p className="text-muted-foreground">{t("school.noPupils")}</p>}
        <ul className="flex flex-col gap-1">
          {klass.pupils.map((p) => (
            <li key={p.id} className="flex min-h-11 flex-wrap items-center justify-between gap-3">
              <span>
                {p.display_name}
                {p.generated && <span className="ms-2 rounded-full border border-border px-2 text-xs text-muted-foreground">{t("school.generated")}</span>}
                {p.consent_status === "pending" && <span className="ms-2 rounded-full border border-danger px-2 text-xs text-danger">{t("school.consentPending")}</span>}
              </span>
              <span className="flex items-center gap-3 text-sm">
                <span dir="ltr" className="font-mono text-muted-foreground">{p.username}</span>
                <button type="button" className="min-h-11 underline" onClick={() => run(async () => { setIssued([await schoolsApi.reset(p.id)]); })}>
                  {t("school.resetSignIn")}
                </button>
                {klass.can_manage && (
                  <button type="button" className="min-h-11 underline" onClick={() => run(async () => { await schoolsApi.leave(p.id); })}>
                    {t("school.leaves")}
                  </button>
                )}
              </span>
              {klass.can_manage && !p.generated && (
                <PaperConsent name={p.display_name} status={p.consent_status}
                  onSave={(give, reference) => run(async () => { await schoolsApi.schoolConsent(p.id, give, reference); })} />
              )}
            </li>
          ))}
        </ul>
        <AddPupils onAdd={(names) => run(async () => { setIssued((await schoolsApi.addPupils(id, names)).sign_ins); })} />
        <div className="mt-3 flex flex-wrap gap-3">
          <Button variant="ghost" onClick={() => run(async () => { setIssued((await schoolsApi.generated(id, 5)).sign_ins); })}>
            {t("school.addGenerated")}
          </Button>
        </div>
        <p className="mt-3 text-sm text-muted-foreground">{t("school.realPupilsRules")}</p>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold text-heading">{t("school.joinTitle")}</h2>
        <p className="mb-3 text-sm text-muted-foreground">{t("school.joinHint")}</p>
        <p className="mb-3 text-sm">{t("classCode.where")} <bdi dir="ltr" className="font-mono text-heading">{typeof window === "undefined" ? "" : window.location.host}/class-code</bdi></p>
        {code && (
          <p className="mb-3">
            {t("school.codeIs")} <strong dir="ltr" className="font-mono text-2xl tracking-widest text-heading">{code.code}</strong>
            <span className="ms-2 text-sm text-muted-foreground">{t("school.codeExpires", { date: when(code.expires_at) })}</span>
          </p>
        )}
        <div className="flex flex-wrap gap-3">
          <Button variant="ghost" onClick={() => run(async () => setCode(await schoolsApi.joinCode(id)))}>{t("school.newCode")}</Button>
          <Button variant="danger" onClick={() => run(async () => { await schoolsApi.revokeCodes(id); setCode(null); })}>{t("school.stopCodes")}</Button>
        </div>
        <Expected classId={id} />
        {klass.join_requests.length > 0 && (
          <ul className="mt-5 flex flex-col gap-2 border-t border-border pt-5">
            {klass.join_requests.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-3">
                <span>{t("school.wantsToJoin", { name: r.display_name })}</span>
                <span className="flex gap-2">
                  <Button onClick={() => run(() => schoolsApi.decide(id, r.id, true).then(() => undefined))}>{t("school.approve")}</Button>
                  <Button variant="danger" onClick={() => run(() => schoolsApi.decide(id, r.id, false).then(() => undefined))}>{t("school.refuse")}</Button>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Teachers klass={klass} onChange={load} />
      <Link href={`/app/school/settings/class/${id}`} className="w-fit text-sm underline">{t("school.classSettings")}</Link>
    </div>
  );
}

/** For a parent who signs on paper, or tells the school they have changed their mind. */
function PaperConsent({ name, status, onSave }: { name: string; status: ClassDetail["pupils"][number]["consent_status"]; onSave: (give: boolean, reference: string | null) => Promise<void> }) {
  const t = useT();
  const [reference, setReference] = useState("");
  const [sure, setSure] = useState(false);
  const given = status === "given";
  return (
    <details className="w-full">
      <summary className="inline-flex min-h-11 cursor-pointer items-center text-sm underline">{t(given ? "paperConsent.withdraw" : "paperConsent.open", { name })}</summary>
      <form className="flex flex-col gap-3 pb-3" onSubmit={(e) => { e.preventDefault(); void onSave(!given, given ? null : reference.trim()); }}>
        <p className="text-sm text-muted-foreground">{t(given ? "paperConsent.withdrawHint" : "paperConsent.hint")}</p>
        {!given && <Field label={t("paperConsent.reference")} required maxLength={80} value={reference} onChange={(e) => setReference(e.target.value)} />}
        {given && <Tick label={t("paperConsent.sure")} checked={sure} onChange={setSure} />}
        <Button type="submit" variant={given ? "danger" : undefined} className="w-fit" disabled={given ? !sure : !reference.trim()}>{t(given ? "paperConsent.withdrawSave" : "paperConsent.save")}</Button>
      </form>
    </details>
  );
}

/** Names the teacher expects: a pupil who types the code with one of them is let in at once. */
function Expected({ classId }: { classId: string }) {
  const t = useT();
  const [text, setText] = useState("");
  const [added, setAdded] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const names = text.split("\n").map((n) => n.trim()).filter(Boolean);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setAdded(null); setError(null);
    try { setAdded((await schoolsApi.expected(classId, names)).added); setText(""); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("school.saveFailed")); }
  }
  return (
    <details className="mt-4">
      <summary className="inline-flex min-h-11 cursor-pointer items-center font-medium underline">{t("classCode.expect")}</summary>
      <form onSubmit={submit} className="mt-2 flex flex-col gap-3">
        <TextArea label={t("classCode.expectLabel")} hint={t("classCode.expectHint")} value={text} onChange={(e) => setText(e.target.value)} />
        <Button type="submit" className="w-fit" disabled={names.length === 0 || names.length > 60}>{t("classCode.expectSave")}</Button>
        <p role="status">{added !== null && t("classCode.expectSaved", { count: added })}</p>
        <ErrorNote message={error} />
      </form>
    </details>
  );
}

function AddPupils({ onAdd }: { onAdd: (names: string[]) => Promise<void> }) {
  const t = useT();
  const [text, setText] = useState("");
  const names = text.split("\n").map((n) => n.trim()).filter(Boolean);
  return (
    <form
      onSubmit={async (e) => { e.preventDefault(); await onAdd(names); setText(""); }}
      className="mt-5 flex flex-col gap-2 border-t border-border pt-5"
    >
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("school.addPupilsLabel")}</span>
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3}
          className="w-full rounded-sm border border-border bg-background px-3 py-2" />
      </label>
      <p className="text-sm text-muted-foreground">{t("school.addPupilsHint")}</p>
      <Button type="submit" className="w-fit" disabled={names.length === 0}>{t("school.addPupils")}</Button>
    </form>
  );
}

function Teachers({ klass, onChange }: { klass: ClassDetail; onChange: () => Promise<void> }) {
  const t = useT();
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  async function add(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try { await schoolsApi.assignTeacher(klass.id, email); setEmail(""); await onChange(); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("school.saveFailed")); }
  }
  return (
    <Card>
      <h2 className="mb-3 font-semibold text-heading">{t("school.teachers")}</h2>
      <ul className="flex flex-col gap-1">
        {klass.teachers.map((m) => (
          <li key={m.membership_id} className="flex min-h-11 items-center justify-between gap-3">
            {/* The name the school gave the teacher; the sign-in email only where there is no name yet, or for whoever manages the class. */}
            <span className="flex min-w-0 flex-col">
              <span>{m.name ?? <span className="break-all" dir="ltr">{m.email}</span>}</span>
              {m.name && klass.can_manage && <span className="break-all text-sm text-muted-foreground" dir="ltr">{m.email}</span>}
            </span>
            {klass.can_manage && (
              <button type="button" className="min-h-11 text-sm underline" onClick={async () => { await schoolsApi.unassignTeacher(klass.id, m.membership_id); await onChange(); }}>
                {t("school.remove")}
              </button>
            )}
          </li>
        ))}
      </ul>
      {klass.can_manage && (
        <form onSubmit={add} className="mt-5 flex flex-wrap items-end gap-3 border-t border-border pt-5">
          <div className="min-w-48 flex-1"><Field label={t("school.teacherEmail")} type="email" dir="ltr" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
          <Button type="submit" disabled={!email}>{t("school.assign")}</Button>
        </form>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}
