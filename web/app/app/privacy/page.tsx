"use client";

import { useEffect, useState } from "react";
import { Download, ShieldCheck, Trash2, UserX } from "lucide-react";
import { ApiError, api, csrf, get, post, put, type Student } from "@/lib/api";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote, Field, PasswordField } from "@/components/ui";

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
  const mine = me.students.filter((s) => s.controlled_by_me);
  const managedForMe = me.students.filter((s) => !s.controlled_by_me);
  // A child's own sign-in belongs to the family account, which the parent closes.
  const childLogin = me.students.some((s) => s.signs_in_here && !s.managed_by_me);

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow="Account" title="Privacy and data">
        See, download or delete what Examutor holds. We keep only what your practice needs, we never sell it, and there are no ads or tracking.
      </PageTitle>

      {mine.map((s) => (
        <StudentData key={s.id} student={s} onChange={reload} />
      ))}
      {managedForMe.map((s) => (
        <ManagedByParent key={s.id} student={s} onChange={reload} />
      ))}
      {mine.length === 0 && managedForMe.length === 0 && (
        <Card>There is no student on this account yet, so there is no study data to show.</Card>
      )}

      <AccountData email={me.email} hasPassword={me.has_password ?? true} childLogin={childLogin} staff={me.role !== "guardian" && me.role !== "student"} />

      <Card className="flex flex-col gap-3">
        <h2 className="flex items-center gap-2 text-xl font-semibold text-heading">
          <ShieldCheck aria-hidden className="size-5 text-primary" /> How long we keep things
        </h2>
        <ul className="flex list-disc flex-col gap-1.5 ps-5 text-sm text-muted-foreground">
          <li>Answers, results and progress: while the account is open.</li>
          <li>AI tutor conversations: 90 days, then made anonymous (kept up to 24 months to improve the tutor, then deleted).</li>
          <li>A closed account: its data is deleted 14 days after closing.</li>
          <li>An account nobody signs in to for 24 months is closed, after a warning email a month before.</li>
          <li>Consent records are kept for 6 years and payment records as long as tax law requires, with nothing else attached.</li>
        </ul>
        <p className="text-sm text-muted-foreground">
          The full text is in the{" "}
          <a href="/legal/privacy" className="font-medium text-primary underline underline-offset-4">privacy policy</a> and the{" "}
          <a href="/legal/data-retention" className="font-medium text-primary underline underline-offset-4">data retention policy</a>.
          To correct something, or for any other request, write to{" "}
          <a href="mailto:privacy@examutor.com" className="font-medium text-primary underline underline-offset-4">privacy@examutor.com</a>.
          We answer within 30 days.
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
  const [typed, setTyped] = useState("");
  const who = student.is_self ? "you" : student.nickname;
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
    }, "Could not change that setting.");
  const remove = () =>
    run(async () => {
      await api("DELETE", `/students/${student.id}`);
      setDeleting(false);
      await onChange();
    }, "Could not delete. Try again.");
  const endLink = () =>
    run(async () => {
      await api("DELETE", `/students/${student.id}/guardian-link`);
      await onChange();
    }, "Could not change that. Try again.");

  return (
    <Card className="flex flex-col gap-4">
      <h2 className="font-display text-3xl leading-[0.9]">{student.is_self ? `${student.nickname} (you)` : student.nickname}</h2>

      <div className="flex flex-col gap-1">
        <h3 className="font-semibold text-heading">Choices</h3>
        <label className="flex min-h-11 items-center gap-3">
          <input type="checkbox" className="size-5 shrink-0" disabled={busy || !student.consents.guardian_consent} checked={student.consents.ai_tutor} onChange={(e) => consent("ai_tutor", e.target.checked)} />
          <span>Allow the AI tutor. Questions {who === "you" ? "you ask" : `${who} asks`} are sent to our AI provider without a name or email.</span>
        </label>
        <label className="flex min-h-11 items-center gap-3">
          <input type="checkbox" className="size-5 shrink-0" disabled={busy} checked={student.consents.research} onChange={(e) => consent("research", e.target.checked)} />
          <span>Allow answers to be used, without names, for long-term research into fairer questions. Off unless you turn it on.</span>
        </label>
        {student.managed_by_me && (
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" className="size-5 shrink-0" disabled={busy} checked={student.consents.marketing} onChange={(e) => consent("marketing", e.target.checked)} />
            <span>Send product news and offers to me by email. Off unless you turn it on. Account and security emails always come.</span>
          </label>
        )}
      </div>

      <div className="flex flex-col gap-2">
        <h3 className="font-semibold text-heading">A copy of the data</h3>
        <p className="text-sm text-muted-foreground">
          Everything held about {who}: profile, answers, results, progress, plan, packages, tutor conversations and consent history, as one file. It holds personal information, so keep it somewhere safe.
        </p>
        <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={() => run(() => download(`/students/${student.id}/export`, fileName(student.nickname)), "Could not make the copy. Try again.")}>
          <Download aria-hidden className="size-4" /> Download {student.is_self ? "my" : `${student.nickname}'s`} data
        </Button>
      </div>

      {linkedParent && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">Your parent or guardian</h3>
          <p className="text-sm text-muted-foreground">
            You are 18 or older, so this account is yours. Your parent or guardian is still linked because you asked to keep them. You can end that now; they will no longer see your progress or manage your data.
          </p>
          <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={endLink}>
            <UserX aria-hidden className="size-4" /> End my parent&apos;s access
          </Button>
        </div>
      )}

      {!student.is_self && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">Withdraw consent and delete {student.nickname}</h3>
          <p className="text-sm text-muted-foreground">
            Withdrawing consent for the core service ends {student.nickname}&apos;s access, so this deletes {student.nickname}&apos;s profile, answers, results, plan, packages and tutor conversations now. It cannot be undone, and a paid package is not moved to another student. Consent records are kept as the retention policy says.
          </p>
          {deleting ? (
            <div className="flex flex-col gap-3 rounded-[var(--radius-md)] border border-danger p-4">
              <Field label={`Type ${student.nickname} to confirm`} value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
              <div className="flex flex-wrap gap-3">
                <Button variant="danger" disabled={busy || typed.trim() !== student.nickname} onClick={remove}>
                  <Trash2 aria-hidden className="size-4" /> Delete for good
                </Button>
                <Button variant="ghost" onClick={() => { setDeleting(false); setTyped(""); }}>Keep {student.nickname}</Button>
              </div>
            </div>
          ) : (
            <Button variant="danger" className="sm:w-fit" onClick={() => setDeleting(true)}>
              <Trash2 aria-hidden className="size-4" /> Withdraw consent and delete {student.nickname}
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
  const [error, setError] = useState<string | null>(null);
  async function keep(value: boolean) {
    setError(null);
    try {
      await put(`/students/${student.id}/guardian-link`, { keep: value });
      await onChange();
    } catch (err) {
      setError(problem(err, "Could not change that setting."));
    }
  }
  return (
    <Card className="flex flex-col gap-3">
      <h2 className="font-display text-3xl leading-[0.9]">{student.nickname}</h2>
      <p className="text-muted-foreground">
        Your parent or guardian looks after your data and your consents until you are 18. Ask them if you want a copy of your data, or want something corrected or deleted.
      </p>
      {student.signs_in_here && (
        <>
          <p className="text-sm text-muted-foreground">
            When you turn 18 the account becomes yours and your parent&apos;s access ends. We email you both about a month before.
          </p>
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" className="size-5 shrink-0" checked={student.keep_guardian_linked ?? false} onChange={(e) => keep(e.target.checked)} />
            <span>Keep my parent or guardian linked after I turn 18</span>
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
      await download("/account/export", "examutor-account-data.json");
    } catch (err) {
      setError(problem(err, "Could not make the copy. Try again."));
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
      setError(problem(err, "Could not close the account. Try again."));
    } finally {
      setBusy(false);
    }
  }

  if (closed) {
    return (
      <Card className="flex flex-col gap-3">
        <h2 role="status" className="text-xl font-semibold text-heading">Your account is closed</h2>
        <p className="text-muted-foreground">
          Nobody can sign in to it now, and its data is deleted on {closed.data_deleted_on_text}. We have emailed {email} to confirm. If you change your mind, write to support@examutor.com from that address before then.
        </p>
        <a href="/" className="font-medium text-primary underline underline-offset-4">Back to the Examutor home page</a>
      </Card>
    );
  }
  return (
    <Card className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold text-heading">Your account</h2>
      <p className="break-all text-sm text-muted-foreground">Signed in as {email}</p>
      <div className="flex flex-col gap-2">
        <p className="text-sm text-muted-foreground">
          One file with your account record, your consent and payment history{childLogin ? "" : ", and every student on the account"}. It starts with a short summary in plain words, then the full records. Each student also has their own download above.
        </p>
        <Button variant="ghost" className="sm:w-fit" disabled={busy} onClick={copy}>
          <Download aria-hidden className="size-4" /> Download all my data
        </Button>
      </div>
      {staff && (
        <p className="text-sm text-muted-foreground">
          This is a staff account, so there is no close button here. The owner closes staff accounts. To close it, write to privacy@examutor.com.
        </p>
      )}
      {childLogin && (
        <p className="text-sm text-muted-foreground">Your sign-in is part of your family&apos;s account. Your parent or guardian can close it.</p>
      )}
      {canClose && (
        <div className="flex flex-col gap-2">
          <h3 className="font-semibold text-heading">Close the account</h3>
          <p className="text-sm text-muted-foreground">
            Closing signs every device out at once, including a child&apos;s own sign-in. Everything on the account is deleted 14 days later: students, answers, results, plans, packages and tutor conversations. Until then you can ask us to reopen it. Payment records are kept as tax law requires.
          </p>
          {check && check.active_packages.length > 0 && (
            <div role="note" className="rounded-md border border-energy p-3 text-sm">
              <p className="font-semibold text-heading">You still have access you may have paid for:</p>
              <ul className="mt-1 list-disc ps-5 text-muted-foreground">
                {check.active_packages.map((p, i) => (
                  <li key={i}>
                    {p.name}
                    {p.ends_at ? `, until ${new Date(p.ends_at).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" })}` : ""}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-muted-foreground">
                Closing ends it at once, and access is not moved to another account.
                {check.has_paid && (
                  <>
                    {" "}Whether you can get a refund depends on how much you have used: see the{" "}
                    <a href="/legal/terms" className="font-medium text-primary underline underline-offset-4">refund terms</a> first, or write to{" "}
                    <a href="mailto:support@examutor.com" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>.
                  </>
                )}
              </p>
            </div>
          )}
          {closing ? (
            <form onSubmit={close} className="flex flex-col gap-3 rounded-[var(--radius-md)] border border-danger p-4">
              {hasPassword && (
                <PasswordField label="Your password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
              )}
              <Field label="Type CLOSE to confirm" value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
              <div className="flex flex-wrap gap-3">
                <Button type="submit" variant="danger" disabled={busy || typed.trim() !== "CLOSE"}>Close my account</Button>
                <Button type="button" variant="ghost" onClick={() => { setClosing(false); setTyped(""); setPassword(""); }}>Keep my account</Button>
              </div>
            </form>
          ) : (
            <Button variant="danger" className="sm:w-fit" onClick={() => setClosing(true)}>Close my account</Button>
          )}
        </div>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}
