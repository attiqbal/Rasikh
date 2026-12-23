"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Download, ShieldCheck, Trash2, UserX } from "lucide-react";
import { ApiError, api, csrf, get, post, put, type Student } from "@/lib/api";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote, Field, PasswordField } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

// "Privacy and data": everything the privacy policy says an account holder can do, in one place.
// See and download what is held, change the optional consents, delete a student, close the
// account. The server checks who may do each of these (the guardian, or the student from 18);
// this page only shows the buttons that will work for the person signed in.

type Closed = { data_deleted_on_text: string };

/** Fetch a JSON copy and hand it to the browser as a file. */
async function download(path: string, name: string) {
  const data = await get<unknown>(path);
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

const fileName = (nickname: string) => `examutor-${nickname.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "student"}-data.json`;
const problem = (err: unknown, fallback: string) => (err instanceof ApiError ? err.message : fallback);

export default function PrivacyAndData() {
  const { me, reload } = useMe();
  const t = useT();
  const mine = me.students.filter((s) => s.controlled_by_me);
  const managedForMe = me.students.filter((s) => !s.controlled_by_me);
  // A child's own sign-in belongs to the family account, which the parent closes.
  const childLogin = me.students.some((s) => s.signs_in_here && !s.managed_by_me);

  if (me.school_pupil) {
    return (
      <div className="flex flex-col gap-5">
        <PageTitle eyebrow={t("nav.account")} title={t("nav.privacy")}>{t("privacy.schoolIntro", { name: t("common.brand") })}</PageTitle>
        <Card>{t("privacy.schoolPupil")}</Card>
        <Link href="/app/ai-use" className="w-fit font-semibold text-primary underline underline-offset-4">{t("aiUse.title")}</Link>
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={t("nav.account")} title={t("nav.privacy")}>
        {t("privacy.intro", { name: t("common.brand") })}
      </PageTitle>

      {mine.map((s) => (
        <StudentData key={s.id} student={s} onChange={reload} />
      ))}
      {managedForMe.map((s) => (
        <ManagedByParent key={s.id} student={s} onChange={reload} />
      ))}
      {mine.length === 0 && managedForMe.length === 0 && (
        <Card>{t("privacy.noStudent")}</Card>
      )}

      <AccountData email={me.email} hasPassword={me.has_password ?? true} childLogin={childLogin} staff={me.role !== "guardian" && me.role !== "student"} />

      <Link href="/app/ai-use" className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("aiUse.title")}</Link>

      <Card className="flex flex-col gap-3">
        <h2 className="flex items-center gap-2 text-xl font-semibold text-heading">
          <ShieldCheck aria-hidden className="size-5 text-primary" /> {t("privacy.howLong")}
        </h2>
        <ul className="flex list-disc flex-col gap-1.5 ps-5 text-sm text-muted-foreground">
          {["keep1", "keep2", "keep3", "keep4", "keep5"].map((k) => <li key={k}>{t(`privacy.${k}`)}</li>)}
        </ul>
        <p className="text-sm text-muted-foreground">
          {richT(t("privacy.fullText"), {
            policy: <a href="/legal/privacy" className="font-medium text-primary underline underline-offset-4">{t("privacy.policy")}</a>,
            retention: <a href="/legal/data-retention" className="font-medium text-primary underline underline-offset-4">{t("privacy.retention")}</a>,
            email: <a href="mailto:privacy@examutor.com" dir="ltr" className="font-medium text-primary underline underline-offset-4">privacy@examutor.com</a>,
          })}
        </p>
      </Card>
    </div>
  );
}

/** One student whose data this account decides about. */
function StudentData({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const t = useT();
  const [typed, setTyped] = useState("");
  const linkedParent = student.signs_in_here && !student.managed_by_me;

  async function run(fn: () => Promise<unknown>, fallback: string) {
    setError(null);
    setBusy(true);
    try {
      await fn();
    } catch (err) {
      setError(problem(err, fallback));
    } finally {
      setBusy(false);
    }
  }
  const consent = (kind: "ai_tutor" | "research" | "marketing", granted: boolean) =>
    run(async () => {
      await put(`/students/${student.id}/consents/${kind}`, { granted });
      await onChange();
    }, t("family.settingFailed"));
  const remove = () =>
    run(async () => {
      await api("DELETE", `/students/${student.id}`);
      setDeleting(false);
      await onChange();
    }, t("privacy.deleteFailed"));
  const endLink = () =>
    run(async () => {
      await api("DELETE", `/students/${student.id}/guardian-link`);
      await onChange();
    }, t("privacy.changeFailed"));

  return (
    <Card className="flex flex-col gap-4">
      <h2 className="font-display text-3xl leading-[0.9]">{student.is_self ? `${student.nickname} ${t("family.you")}` : student.nickname}</h2>

      <div className="flex flex-col gap-1">
        <h3 className="font-semibold text-heading">{t("privacy.choices")}</h3>
        <label className="flex min-h-11 items-center gap-3">
          <input type="checkbox" className="size-5 shrink-0" disabled={busy || !student.consents.guardian_consent} checked={student.consents.ai_tutor} onChange={(e) => consent("ai_tutor", e.target.checked)} />
          <span>{student.is_self ? t("privacy.tutorSelf") : t("privacy.tutorChild", { name: student.nickname })}</span>
        </label>
        <label className="flex min-h-11 items-center gap-3">
          <input type="checkbox" className="size-5 shrink-0" disabled={busy} checked={student.consents.research} onChange={(e) => consent("research", e.target.checked)} />
          <span>{t("privacy.research")}</span>
        </label>
        {student.managed_by_me && (
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" className="size-5 shrink-0" disabled={busy} checked={student.consents.marketing} onChange={(e) => consent("marketing", e.target.checked)} />
            <span>{t("privacy.marketing")}</span>
          </label>
        )}
      </div>

      <div className="flex flex-col gap-2">
        <h3 className="font-semibold text-heading">{t("privacy.copyTitle")}</h3>
        <p className="text-sm text-muted-foreground">
          {student.is_self ? t("privacy.copySelf") : t("privacy.copyChild", { name: student.nickname })}
        </p>
        <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={() => run(() => download(`/students/${student.id}/export`, fileName(student.nickname)), t("privacy.copyFailed"))}>
          <Download aria-hidden className="size-4" /> {student.is_self ? t("privacy.downloadMine") : t("privacy.downloadChild", { name: student.nickname })}
        </Button>
      </div>

      {linkedParent && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">{t("privacy.parentTitle")}</h3>
          <p className="text-sm text-muted-foreground">
            {t("privacy.parentBody")}
          </p>
          <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={endLink}>
            <UserX aria-hidden className="size-4" /> {t("privacy.endParent")}
          </Button>
        </div>
      )}

      {!student.is_self && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">{t("privacy.withdraw", { name: student.nickname })}</h3>
          <p className="text-sm text-muted-foreground">
            {t("privacy.withdrawBody", { name: student.nickname })}
          </p>
          {deleting ? (
            <div className="flex flex-col gap-3 rounded-[var(--radius-md)] border border-danger p-4">
              <Field label={t("privacy.typeToConfirm", { name: student.nickname })} value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
              <div className="flex flex-wrap gap-3">
                <Button variant="danger" disabled={busy || typed.trim() !== student.nickname} onClick={remove}>
                  <Trash2 aria-hidden className="size-4" /> {t("privacy.deleteForGood")}
                </Button>
                <Button variant="ghost" onClick={() => { setDeleting(false); setTyped(""); }}>{t("privacy.keepName", { name: student.nickname })}</Button>
              </div>
            </div>
          ) : (
            <Button variant="danger" className="sm:w-fit" onClick={() => setDeleting(true)}>
              <Trash2 aria-hidden className="size-4" /> {t("privacy.withdraw", { name: student.nickname })}
            </Button>
          )}
        </div>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}

/** A student under 18 signed in to their own profile: the parent decides, the student is told. */
function ManagedByParent({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  async function keep(value: boolean) {
    setError(null);
    try {
      await put(`/students/${student.id}/guardian-link`, { keep: value });
      await onChange();
    } catch (err) {
      setError(problem(err, t("family.settingFailed")));
    }
  }
  return (
    <Card className="flex flex-col gap-3">
      <h2 className="font-display text-3xl leading-[0.9]">{student.nickname}</h2>
      <p className="text-muted-foreground">
        {t("privacy.managed")}
      </p>
      {student.signs_in_here && (
        <>
          <p className="text-sm text-muted-foreground">
            {t("privacy.turn18")}
          </p>
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" className="size-5 shrink-0" checked={student.keep_guardian_linked ?? false} onChange={(e) => keep(e.target.checked)} />
            <span>{t("privacy.keepLinked")}</span>
          </label>
        </>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}

/** The account itself: a copy of everything, and closing it. */
type CloseCheck = {
  can_close: boolean;
  has_paid: boolean;
  active_packages: { name: string; source: string; paid: boolean; ends_at: string | null }[];
};

function AccountData({ email, hasPassword, childLogin, staff }: { email: string; hasPassword: boolean; childLogin: boolean; staff: boolean }) {
  const [check, setCheck] = useState<CloseCheck | null>(null);
  const locale = useLocale();
  const t = useT();
  useEffect(() => {
    get<CloseCheck>("/account/close-check").then(setCheck).catch(() => setCheck(null));
  }, []);
  const canClose = !staff && !childLogin && (check?.can_close ?? true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [closing, setClosing] = useState(false);
  const [password, setPassword] = useState("");
  const [typed, setTyped] = useState("");
  const [closed, setClosed] = useState<Closed | null>(null);

  async function copy() {
    setError(null);
    setBusy(true);
    try {
      await download("/account/export", "rasikh-account-data.json");
    } catch (err) {
      setError(problem(err, t("privacy.copyFailed")));
    } finally {
      setBusy(false);
    }
  }
  async function close(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const r = await post<Closed>("/account/close", { password, confirm: "CLOSE" });
      csrf.clear();
      setClosed(r);
    } catch (err) {
      setError(problem(err, t("privacy.closeFailed")));
    } finally {
      setBusy(false);
    }
  }

  if (closed) {
    return (
      <Card className="flex flex-col gap-3">
        <h2 role="status" className="text-xl font-semibold text-heading">{t("privacy.closed")}</h2>
        <p className="text-muted-foreground">
          {t("privacy.closedBody", { date: closed.data_deleted_on_text, email, support: "support@examutor.com" })}
        </p>
        <a href="/" className="font-medium text-primary underline underline-offset-4">{t("privacy.backHome", { name: t("common.brand") })}</a>
      </Card>
    );
  }
  return (
    <Card className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold text-heading">{t("choose.account")}</h2>
      <p className="break-all text-sm text-muted-foreground">{t("privacy.signedInAs")} <span dir="ltr">{email}</span></p>
      <div className="flex flex-col gap-2">
        <p className="text-sm text-muted-foreground">
          {childLogin ? t("privacy.accountFileChild") : t("privacy.accountFile")}
        </p>
        <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={copy}>
          <Download aria-hidden className="size-4" /> {t("privacy.downloadAll")}
        </Button>
      </div>
      {staff && (
        <p className="text-sm text-muted-foreground">
          {t("privacy.staff", { email: "privacy@examutor.com" })}
        </p>
      )}
      {childLogin && (
        <p className="text-sm text-muted-foreground">{t("privacy.childLogin")}</p>
      )}
      {canClose && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">{t("privacy.closeTitle")}</h3>
          <p className="text-sm text-muted-foreground">
            {t("privacy.closeBody")}
          </p>
          {check && check.active_packages.length > 0 && (
            <div role="note" className="rounded-md border border-energy p-3 text-sm">
              <p className="font-semibold text-heading">{t("privacy.stillAccess")}</p>
              <ul className="mt-1 list-disc ps-5 text-muted-foreground">
                {check.active_packages.map((p, i) => (
                  <li key={i}>
                    {p.name}
                    {p.ends_at ? t("privacy.until", { date: new Date(p.ends_at).toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" }) }) : ""}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-muted-foreground">
                {t("privacy.endsAtOnce")}
                {check.has_paid && (
                  <>
                    {" "}
                    {richT(t("privacy.refund"), {
                      terms: <a href="/legal/terms" className="font-medium text-primary underline underline-offset-4">{t("privacy.refundTerms")}</a>,
                      email: <a href="mailto:support@examutor.com" dir="ltr" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>,
                    })}
                  </>
                )}
              </p>
            </div>
          )}
          {closing ? (
            <form onSubmit={close} className="flex flex-col gap-3 rounded-[var(--radius-md)] border border-danger p-4">
              {hasPassword && (
                <PasswordField label={t("account.yourPassword")} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
              )}
              <Field label={t("privacy.typeClose")} value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
              <div className="flex flex-wrap gap-3">
                <Button type="submit" variant="danger" disabled={busy || typed.trim() !== "CLOSE"}>{t("privacy.closeMine")}</Button>
                <Button type="button" variant="ghost" onClick={() => { setClosing(false); setTyped(""); setPassword(""); }}>{t("privacy.keepMine")}</Button>
              </div>
            </form>
          ) : (
            <Button variant="danger" className="sm:w-fit" onClick={() => setClosing(true)}>{t("privacy.closeMine")}</Button>
          )}
        </div>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}
