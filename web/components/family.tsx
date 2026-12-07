"use client";

import { useEffect, useState } from "react";
import { CalendarCheck, ChevronDown, Flame, Target } from "lucide-react";
import { api, ApiError, get, patch, post, put, type ChildSignIn, type PlanState, type SkillMap, type Student } from "@/lib/api";
import { ageText } from "@/lib/age";
import { examName, skillName } from "@/lib/catalogue";
import { useProgress } from "@/components/streak";
import { Button, Card, ErrorNote, Field } from "@/components/ui";

// One card per student on the family dashboard (/app): streak and this week, skills, the study
// plan, a door into their area, and the parent's settings for that student. Everything comes
// from the student's own endpoints, which check that this account owns the student.

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
const DAY = ["S", "M", "T", "W", "T", "F", "S"];

// Skills and plans belong to a course: the card asks for the one being shown, never the SAT's
// by default (a GRE student has no SAT skills).
function useSkills(id: string, exam: string) {
  const [m, setM] = useState<SkillMap | null>(null);
  useEffect(() => {
    setM(null);
    get<SkillMap>(`/students/${id}/skills?exam=${encodeURIComponent(exam)}`).then(setM).catch(() => setM(null));
  }, [id, exam]);
  return m;
}

function usePlan(id: string, exam: string) {
  const [p, setP] = useState<PlanState | null>(null);
  useEffect(() => {
    setP(null);
    get<PlanState>(`/students/${id}/study-plan?exam=${encodeURIComponent(exam)}&tz=${encodeURIComponent(tz())}`)
      .then(setP)
      .catch(() => setP(null));
  }, [id, exam]);
  return p;
}

export function StudentCard({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const ready = student.consents.guardian_consent;
  const [exam, setExam] = useState(student.exams[0] ?? "sat");
  return (
    <Card className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="font-display text-3xl leading-[0.95]">
            {student.nickname}
            {student.is_self && <span className="ms-2 align-middle text-sm font-sans text-muted-foreground">(you)</span>}
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Age {ageText(student.age_band)} · {student.exams.map(examName).join(", ") || "No course yet"}
          </p>
        </div>
        {ready ? (
          <a
            href={`/app/s/${student.id}`}
            className="inline-flex min-h-11 items-center rounded-full bg-primary px-5 font-semibold text-primary-foreground"
          >
            {student.is_self ? "Study now" : `Open ${student.nickname}'s area`}
          </a>
        ) : (
          <span className="rounded-full bg-accent px-3 py-1 text-sm font-semibold text-accent-foreground">
            Waiting for your consent email
          </span>
        )}
      </div>
      {ready ? (
        <>
          {student.exams.length > 1 && (
            <div role="group" aria-label="Course shown" className="flex flex-wrap gap-2">
              {student.exams.map((e) => (
                <button
                  key={e}
                  type="button"
                  aria-pressed={e === exam}
                  onClick={() => setExam(e)}
                  className={`min-h-11 rounded-full border px-4 text-sm font-semibold ${e === exam ? "border-primary bg-primary text-primary-foreground" : "border-border text-heading"}`}
                >
                  {examName(e)}
                </button>
              ))}
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-3">
            <ActivityTile id={student.id} />
            <SkillsTile id={student.id} exam={exam} />
            <PlanTile id={student.id} exam={exam} />
          </div>
          <details className="group border-t border-hairline pt-4">
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between font-semibold text-heading [&::-webkit-details-marker]:hidden">
              {student.is_self ? "Your settings" : `Settings for ${student.nickname}`}
              <ChevronDown aria-hidden className="size-5 transition-transform group-open:rotate-180" />
            </summary>
            <ProfileSetting student={student} onChange={onChange} />
            <ExamDateSetting student={student} onChange={onChange} />
            {student.managed_by_me === false ? (
              <p className="mt-2 text-sm text-muted-foreground">
                Your parent or guardian manages your consents and the AI tutor setting.
              </p>
            ) : (
              <TutorSetting student={student} onChange={onChange} />
            )}
            {student.sign_in && <SignInSetting student={student} signIn={student.sign_in} onChange={onChange} />}
          </details>
        </>
      ) : (
        <PendingConsent student={student} onChange={onChange} />
      )}
    </Card>
  );
}

function Tile({ icon: Icon, title, children }: { icon: typeof Flame; title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2 rounded-md bg-background/60 p-4 ring-1 ring-hairline">
      <h3 className="eyebrow flex items-center gap-1.5 text-muted-foreground">
        <Icon aria-hidden className="size-4" />
        {title}
      </h3>
      {children}
    </section>
  );
}

function ActivityTile({ id }: { id: string }) {
  const p = useProgress(id);
  if (!p) return <Tile icon={Flame} title="This week"><p className="text-sm text-muted-foreground">Loading…</p></Tile>;
  return (
    <Tile icon={Flame} title="This week">
      <p className="font-display text-3xl leading-none text-heading">
        {p.streak.current} <span className="text-base font-sans text-muted-foreground">day streak</span>
      </p>
      <ol className="flex gap-1" aria-label="Days practised this week">
        {p.week.map((d) => {
          const day = new Date(`${d.date}T12:00:00`);
          return (
            <li
              key={d.date}
              title={day.toDateString()}
              aria-label={`${day.toDateString()}: ${d.active ? "practised" : "no practice"}`}
              className={`grid size-7 place-items-center rounded-full text-[11px] font-semibold ${d.active ? "bg-energy text-energy-foreground" : "bg-muted text-muted-foreground"}`}
            >
              {DAY[day.getDay()]}
            </li>
          );
        })}
      </ol>
      <p className="text-sm text-muted-foreground">
        Today: {p.today.answered} of {p.today.goal} questions
      </p>
    </Tile>
  );
}

function SkillsTile({ id, exam }: { id: string; exam: string }) {
  const m = useSkills(id, exam);
  if (!m) return <Tile icon={Target} title="Skills"><p className="text-sm text-muted-foreground">Loading…</p></Tile>;
  const n = (level: string) => m.skills.filter((s) => s.level === level).length;
  const total = m.skills.length || 1;
  const strong = n("mastered") + n("solid");
  return (
    <Tile icon={Target} title="Skills">
      <p className="font-display text-3xl leading-none text-heading">
        {strong} <span className="text-base font-sans text-muted-foreground">of {m.skills.length} solid or better</span>
      </p>
      <div className="flex h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className="bg-success" style={{ width: `${(n("mastered") / total) * 100}%` }} />
        <span className="bg-primary" style={{ width: `${(n("solid") / total) * 100}%` }} />
        <span className="bg-energy/70" style={{ width: `${(n("building") / total) * 100}%` }} />
      </div>
      <p className="text-sm text-muted-foreground">
        {m.focus ? <>Working on: {skillName(m.focus)}</> : `${n("building")} skills in progress`}
      </p>
    </Tile>
  );
}

function PlanTile({ id, exam }: { id: string; exam: string }) {
  const p = usePlan(id, exam);
  if (!p) return <Tile icon={CalendarCheck} title="Study plan"><p className="text-sm text-muted-foreground">Loading…</p></Tile>;
  if (!p.enrolled) {
    return (
      <Tile icon={CalendarCheck} title="Study plan">
        <p className="text-heading">No plan yet</p>
        <a href={`/app/s/${id}/plan?course=${exam}`} className="text-sm font-semibold text-primary underline">
          Choose a plan
        </a>
      </Tile>
    );
  }
  const today = p.today;
  return (
    <Tile icon={CalendarCheck} title="Study plan">
      <p className="font-display text-3xl leading-none text-heading">
        {p.progress.percent}% <span className="text-base font-sans text-muted-foreground">of {p.title}</span>
      </p>
      <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className="block h-full bg-primary" style={{ width: `${p.progress.percent}%` }} />
      </div>
      <p className="text-sm text-muted-foreground">
        {p.status === "finished"
          ? "Plan finished"
          : `Day ${Math.min(p.day, p.days)} of ${p.days}` +
            (today ? ` · today ${today.tasks.filter((t) => t.done).length} of ${today.tasks.length} tasks` : "") +
            (p.progress.overdue ? ` · ${p.progress.overdue} to catch up` : "")}
      </p>
    </Tile>
  );
}

/** The AI tutor is a separate choice for the parent or guardian. */
function TutorSetting({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  // Shown at once and put back if the server says no, so the tick never seems to lag.
  const [pending, setPending] = useState<boolean | null>(null);
  async function toggle(granted: boolean) {
    setError(null);
    setPending(granted);
    try {
      await put(`/students/${student.id}/consents/ai_tutor`, { granted });
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change that setting.");
    } finally {
      setPending(null);
    }
  }
  return (
    <div className="mt-2 flex flex-col gap-2">
      <h4 className="font-semibold text-heading">AI tutor</h4>
      <p className="text-sm text-muted-foreground">
        When on, {student.is_self ? "you" : student.nickname} can ask for hints and explanations on practice questions and in lessons. It is never
        available during a mock exam, and it is part of a paid add-on.
      </p>
      <label className="flex min-h-11 items-center gap-3">
        <input type="checkbox" className="size-5" disabled={pending !== null} checked={pending ?? student.consents.ai_tutor} onChange={(e) => toggle(e.target.checked)} />
        <span>Allow the AI tutor{student.is_self ? "" : ` for ${student.nickname}`}</span>
      </label>
      <ErrorNote message={error} />
    </div>
  );
}

/** The child's own sign-in: invite by email, resend, change the email, or end it. */
function SignInSetting({ student, signIn, onChange }: { student: Student; signIn: ChildSignIn; onChange: () => Promise<void> }) {
  const [email, setEmail] = useState(signIn.email ?? "");
  const [editing, setEditing] = useState(signIn.status === "none");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      setEditing(false);
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change that.");
    } finally {
      setBusy(false);
    }
  }
  const invite = () => run(() => put(`/students/${student.id}/sign-in`, { email }));
  const remove = () => run(() => api("DELETE", `/students/${student.id}/sign-in`));
  return (
    <div className="mt-5 flex flex-col gap-2">
      <h4 className="font-semibold text-heading">{student.nickname}&apos;s own sign-in</h4>
      {signIn.status === "active" && (
        <p className="text-sm text-muted-foreground">
          {student.nickname} signs in with <strong>{signIn.email}</strong>. You still see their progress and choose their settings.
        </p>
      )}
      {signIn.status === "invited" && (
        <p className="text-sm text-muted-foreground">
          We sent an invite to <strong>{signIn.email}</strong>. It works for 7 days.
        </p>
      )}
      {signIn.status === "none" && (
        <p className="text-sm text-muted-foreground">
          Add {student.nickname}&apos;s email and we send them a link to set up their own sign-in, with a password or Google.
        </p>
      )}
      {editing ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void invite();
          }}
          className="flex flex-col gap-3"
        >
          <Field label={`${student.nickname}'s email`} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button disabled={busy}>Send invite</Button>
        </form>
      ) : (
        <div className="flex flex-wrap gap-4 text-sm">
          {signIn.status === "invited" && (
            <button onClick={invite} disabled={busy} className="font-semibold text-primary underline">
              Send again
            </button>
          )}
          {signIn.status !== "active" && (
            <button onClick={() => setEditing(true)} className="font-semibold text-primary underline">
              Change email
            </button>
          )}
          {signIn.status !== "none" && (
            <button onClick={remove} disabled={busy} className="font-semibold text-primary underline">
              {signIn.status === "active" ? "End their sign-in" : "Cancel invite"}
            </button>
          )}
        </div>
      )}
      <ErrorNote message={error} />
    </div>
  );
}

/** A student whose parent has not confirmed consent yet: send the email again, or remove them. */
function PendingConsent({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  async function resend() {
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      await post(`/students/${student.id}/consent/resend`);
      setNote("Sent. The new link replaces the old one and works for 7 days. Check your spam folder too.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send it. Try again.");
    } finally {
      setBusy(false);
    }
  }
  async function remove() {
    setBusy(true);
    setError(null);
    try {
      await api("DELETE", `/students/${student.id}`);
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not remove them. Try again.");
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">
        Open the link we emailed you to confirm consent. Until then nothing about {student.nickname} is saved, and if
        you do not confirm within about a week the profile is removed (we email you a reminder first).
        {student.sign_in?.status === "after_consent" &&
          ` Then we send ${student.nickname} a link at ${student.sign_in.email} to set up their own sign-in.`}
      </p>
      <div className="flex flex-wrap gap-4 text-sm">
        <button type="button" onClick={resend} disabled={busy} className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Send the consent email again
        </button>
        <button type="button" onClick={() => setConfirming(true)} disabled={busy} className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Remove {student.nickname}
        </button>
      </div>
      {confirming && (
        <div className="flex flex-col gap-2 rounded-md border border-danger p-3 text-sm">
          <p>Remove {student.nickname}? Nothing has been saved for them yet.</p>
          <div className="flex gap-3">
            <Button variant="danger" onClick={remove} disabled={busy}>Remove {student.nickname}</Button>
            <Button variant="ghost" onClick={() => setConfirming(false)}>Keep</Button>
          </div>
        </div>
      )}
      {note && <p role="status" className="text-sm text-success">{note}</p>}
      <ErrorNote message={error} />
    </div>
  );
}

const TIMING = [
  ["standard", "Standard time"],
  ["time_and_half", "Time and a half"],
  ["double_time", "Double time"],
] as const;

/** Correct the nickname, and (for the parent or the adult themself) the practice timing and age group. */
function ProfileSetting({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const manages = student.managed_by_me !== false || student.controlled_by_me === true;
  const [nickname, setNickname] = useState(student.nickname);
  const [timing, setTiming] = useState(student.timing_profile);
  const [band, setBand] = useState(student.age_band);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const changeBand = manages && !student.is_self && student.age_band !== "18+";
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await patch(`/students/${student.id}`, {
        nickname,
        ...(manages ? { timing_profile: timing } : {}),
        ...(changeBand ? { age_band: band } : {}),
      });
      await onChange();
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save that.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={save} className="mt-4 flex flex-col gap-3">
      <h4 className="font-semibold text-heading">{student.is_self ? "Your profile" : `${student.nickname}'s profile`}</h4>
      <Field label="Nickname" required maxLength={40} hint="1 to 40 letters, numbers, spaces, dots, hyphens or apostrophes." value={nickname} onChange={(e) => setNickname(e.target.value)} />
      {manages && (
        <label className="block">
          <span className="mb-1 block text-sm font-medium">Practice timing</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={timing} onChange={(e) => setTiming(e.target.value)}>
            {TIMING.map(([v, l]) => (
              <option key={v} value={v}>{l}</option>
            ))}
          </select>
          <span className="mt-1 block text-sm text-muted-foreground">A practice setting you choose. It is not an approved accommodation.</span>
        </label>
      )}
      {changeBand && (
        <label className="block">
          <span className="mb-1 block text-sm font-medium">Age</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={band} onChange={(e) => setBand(e.target.value)}>
            <option value="13-15">13 to 15</option>
            <option value="16-17">16 to 17</option>
          </select>
        </label>
      )}
      <ErrorNote message={error} />
      <div className="flex items-center gap-3">
        <Button disabled={busy} className="sm:w-fit">Save</Button>
        {saved && <span role="status" className="text-sm text-success">Saved</span>}
      </div>
    </form>
  );
}

/** The day each real exam is sat (optional): it times the "how did it go?" email. */
function ExamDateSetting({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (student.exams.length === 0) return null;
  async function save(exam: string, value: string) {
    setBusy(true);
    setError(null);
    try {
      await put(`/students/${student.id}/enrolments/${exam}/date`, { exam_date: value || null });
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the date.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mt-5 flex flex-col gap-3">
      <h4 className="font-semibold text-heading">Exam date</h4>
      <p className="text-sm text-muted-foreground">
        Optional. When you know the day of the real exam, add it here and we email you a few days after it to ask how it went.
      </p>
      {student.exams.map((e) => (
        <label key={e} className="block">
          <span className="mb-1 block text-sm font-medium">{examName(e)}</span>
          <input
            type="date"
            disabled={busy}
            min={new Date().toISOString().slice(0, 10)}
            defaultValue={student.exam_dates?.[e] ?? ""}
            onBlur={(ev) => {
              if (ev.target.value !== (student.exam_dates?.[e] ?? "")) void save(e, ev.target.value);
            }}
            className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading sm:w-60"
          />
        </label>
      ))}
      <ErrorNote message={error} />
    </div>
  );
}
