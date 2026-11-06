"use client";

import { useEffect, useState } from "react";
import { CalendarCheck, ChevronDown, Flame, Target } from "lucide-react";
import { api, ApiError, get, put, type ChildSignIn, type PlanState, type SkillMap, type Student } from "@/lib/api";
import { examName, skillName } from "@/lib/catalogue";
import { useProgress } from "@/components/streak";
import { Button, Card, ErrorNote, Field } from "@/components/ui";

// One card per student on the family dashboard (/app): streak and this week, skills, the study
// plan, a door into their area, and the parent's settings for that student. Everything comes
// from the student's own endpoints, which check that this account owns the student.

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
const DAY = ["S", "M", "T", "W", "T", "F", "S"];

function useSkills(id: string) {
  const [m, setM] = useState<SkillMap | null>(null);
  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills`).then(setM).catch(() => setM(null));
  }, [id]);
  return m;
}

function usePlan(id: string) {
  const [p, setP] = useState<PlanState | null>(null);
  useEffect(() => {
    get<PlanState>(`/students/${id}/study-plan?tz=${encodeURIComponent(tz())}`).then(setP).catch(() => setP(null));
  }, [id]);
  return p;
}

export function StudentCard({ student, onChange }: { student: Student; onChange: () => Promise<void> }) {
  const ready = student.consents.guardian_consent;
  return (
    <Card className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="font-display text-3xl leading-[0.95]">
            {student.nickname}
            {student.is_self && <span className="ml-2 align-middle text-sm font-sans text-muted-foreground">(you)</span>}
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Age {student.age_band} · {student.exams.map(examName).join(", ") || "No course yet"}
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
          <div className="grid gap-3 sm:grid-cols-3">
            <ActivityTile id={student.id} />
            <SkillsTile id={student.id} />
            <PlanTile id={student.id} />
          </div>
          <details className="group border-t border-hairline pt-4">
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between font-semibold text-heading [&::-webkit-details-marker]:hidden">
              {student.is_self ? "Your settings" : `Settings for ${student.nickname}`}
              <ChevronDown aria-hidden className="size-5 transition-transform group-open:rotate-180" />
            </summary>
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
        <p className="text-sm text-muted-foreground">
          Open the link we emailed you to confirm consent. Until then nothing about {student.nickname} is saved.
          {student.sign_in?.status === "after_consent" &&
            ` Then we send ${student.nickname} a link at ${student.sign_in.email} to set up their own sign-in.`}
        </p>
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

function SkillsTile({ id }: { id: string }) {
  const m = useSkills(id);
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

function PlanTile({ id }: { id: string }) {
  const p = usePlan(id);
  if (!p) return <Tile icon={CalendarCheck} title="Study plan"><p className="text-sm text-muted-foreground">Loading…</p></Tile>;
  if (!p.enrolled) {
    return (
      <Tile icon={CalendarCheck} title="Study plan">
        <p className="text-heading">No plan yet</p>
        <a href={`/app/s/${id}/plan`} className="text-sm font-semibold text-primary underline">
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
  async function toggle(granted: boolean) {
    setError(null);
    try {
      await put(`/students/${student.id}/consents/ai_tutor`, { granted });
      await onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change that setting.");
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
        <input type="checkbox" className="size-5" checked={student.consents.ai_tutor} onChange={(e) => toggle(e.target.checked)} />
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
