"use client";

import { useState } from "react";
import { ApiError, newKey, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { Button, Card, CourseSelect, ErrorNote, Field } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { StudentCard } from "@/components/family";

// The family dashboard (parent accounts) and "Account and settings" (learner accounts): every
// student this account holds, with progress, plan and settings; add a child; start studying
// yourself. A learner lands in their own area after sign-in and reaches this from the menu.

export default function Dashboard() {
  const { me, reload } = useMe();
  const parent = me.account_type === "parent";
  const invitedChild = me.role === "student"; // a child signed in with their own login
  const own = me.students.find((s) => s.is_self || s.signs_in_here);
  const children = me.students.filter((s) => s !== own);
  const [adding, setAdding] = useState(parent && me.students.length === 0);

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={parent ? "Family" : "Account"} title={parent ? "Your family" : "Account and settings"}>
        {parent
          ? "How each of your children is doing this week, their skills and their plan. Open a child's area to see it as they do."
          : invitedChild
            ? "Your progress and settings."
            : "Your progress and settings. You can also add a child and follow their progress here."}
      </PageTitle>
      {[...(parent ? children : []), ...(own ? [own] : []), ...(parent ? [] : children)].map((s) => (
        <StudentCard key={s.id} student={s} onChange={reload} />
      ))}
      {invitedChild ? null : adding ? (
        <AddChild onDone={async () => { setAdding(false); await reload(); }} />
      ) : (
        <Button variant="ghost" onClick={() => setAdding(true)}>
          {children.length ? "Add another child" : "Add a child"}
        </Button>
      )}
      {!own && !invitedChild && <StudyYourself onDone={reload} />}
    </div>
  );
}

function AddChild({ onDone }: { onDone: () => Promise<void> }) {
  const [nickname, setNickname] = useState("");
  const [email, setEmail] = useState("");
  const [birth, setBirth] = useState("");
  const [band, setBand] = useState("16-17");
  const [timing, setTiming] = useState("standard");
  const [exam, setExam] = useState("sat");
  const [error, setError] = useState<string | null>(null);
  const [key] = useState(() => newKey("student"));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await post(
        "/students",
        {
          nickname,
          age_band: band,
          timing_profile: timing,
          exam,
          ...(email.trim() ? { email: email.trim() } : {}),
          ...(birth ? { birth_date: birth } : {}),
        },
        key,
      );
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add the child.");
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">Add a child</h2>
        <p className="text-sm text-muted-foreground">
          We email you a link to confirm consent. Children must be 13 to 17: adults sign up for themselves. Add their email and, once you confirm, they
          get their own sign-in (a password or Google) that opens their profile on your account.
        </p>
        <Field label="Nickname" required maxLength={40} value={nickname} onChange={(e) => setNickname(e.target.value)} />
        <CourseSelect value={exam} onChange={setExam} label="Which test are they preparing for?" />
        <Field
          label="Their email (optional)"
          type="email"
          hint="Their own address, not yours. You can add it later."
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Field
          label="Date of birth (optional)"
          type="date"
          hint="We work out their age range and the month they turn 18, then forget the date."
          value={birth}
          onChange={(e) => setBirth(e.target.value)}
        />
        <label className={birth ? "hidden" : "block"}>
          <span className="mb-1 block text-sm font-medium">Age</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={band} onChange={(e) => setBand(e.target.value)}>
            <option value="13-15">13 to 15</option>
            <option value="16-17">16 to 17</option>
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium">Practice timing</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={timing} onChange={(e) => setTiming(e.target.value)}>
            <option value="standard">Standard time</option>
            <option value="time_and_half">Time and a half</option>
            <option value="double_time">Double time</option>
          </select>
          <span className="mt-1 block text-sm text-muted-foreground">
            A practice setting you choose. It is not an approved accommodation.
          </span>
        </label>
        <ErrorNote message={error} />
        <Button>Add child</Button>
      </form>
    </Card>
  );
}

/** A parent who wants to study too gets their own profile on the same account. */
function StudyYourself({ onDone }: { onDone: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const [nickname, setNickname] = useState("");
  const [exam, setExam] = useState("sat");
  const [error, setError] = useState<string | null>(null);
  const [key] = useState(() => newKey("self"));
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await post("/students", { nickname, age_band: "18+", for_self: true, exam }, key);
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not set that up.");
    }
  }
  if (!open) {
    return (
      <p className="text-sm text-muted-foreground">
        Want to study too?{" "}
        <button onClick={() => setOpen(true)} className="font-semibold text-primary underline">
          Add your own study profile
        </button>
      </p>
    );
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">Study yourself</h2>
        <p className="text-sm text-muted-foreground">Your own lessons, practice and mocks, on this account.</p>
        <Field label="What should we call you?" required maxLength={40} value={nickname} onChange={(e) => setNickname(e.target.value)} />
        <CourseSelect value={exam} onChange={setExam} />
        <ErrorNote message={error} />
        <Button>Start studying</Button>
      </form>
    </Card>
  );
}
