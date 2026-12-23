"use client";

import { useEffect, useState } from "react";
import { ApiError, newKey, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { Button, Card, CourseSelect, ErrorNote, Field } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { StudentCard } from "@/components/family";
import { useT } from "@/components/i18n-provider";
import { forgetSchoolMe, useSchoolMe } from "@/lib/school-me";
import { usesSchool } from "@/lib/school-nav";

// The family dashboard (parent accounts) and "Account and settings" (learner accounts): every
// student this account holds, with progress, plan and settings; add a child; start studying
// yourself. A learner lands in their own area after sign-in and reaches this from the menu.
// Someone here through a school goes to Today instead, and an adult whose school has not linked
// them yet is told so, before anything about exam preparation.

export default function Dashboard() {
  const { me, reload } = useMe();
  const t = useT();
  const parent = me.account_type === "parent";
  const invitedChild = me.role === "student"; // a child signed in with their own login
  const own = me.students.find((s) => s.is_self || s.signs_in_here);
  const children = me.students.filter((s) => s !== own);
  const [adding, setAdding] = useState(false);
  const school = useSchoolMe();
  const empty = me.students.length === 0;
  const toSchool = empty && usesSchool(school);
  useEffect(() => { if (toSchool) window.location.replace("/app/today"); }, [toSchool]);
  if (empty && (school === undefined || toSchool)) return <p role="status" className="text-muted-foreground">{t("common.loading")}</p>;
  if (empty && parent && !adding) return <Unlinked email={me.email} onAdd={() => setAdding(true)} onDone={reload} />;

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={parent ? t("family.eyebrowFamily") : t("nav.account")} title={parent ? t("nav.yourFamily") : t("nav.accountSettings")}>
        {parent ? t("family.introParent") : invitedChild ? t("family.introChild") : t("family.introLearner")}
      </PageTitle>
      {[...(parent ? children : []), ...(own ? [own] : []), ...(parent ? [] : children)].map((s) => (
        <StudentCard key={s.id} student={s} onChange={reload} />
      ))}
      {invitedChild ? null : adding ? (
        <AddChild onDone={async () => { setAdding(false); await reload(); }} />
      ) : (
        <Button variant="ghost" onClick={() => setAdding(true)}>
          {children.length ? t("family.addAnother") : t("family.addChild")}
        </Button>
      )}
      {!own && !invitedChild && <StudyYourself onDone={reload} />}
    </div>
  );
}

/** An adult account no school has linked yet, with exam preparation as the second choice. */
function Unlinked({ email, onAdd, onDone }: { email: string; onAdd: () => void; onDone: () => Promise<void> }) {
  const t = useT();
  return (
    <div className="flex flex-col gap-5">
      <PageTitle title={t("family.welcomeTitle")} />
      <Card>
        <div className="flex flex-col items-start gap-4">
          <h2 className="text-2xl font-semibold text-heading">{t("family.waitTitle")}</h2>
          <p className="text-muted-foreground">{t("family.waitBody")}</p>
          <p dir="ltr" className="max-w-full break-all rounded-sm border border-border px-3 py-2 font-semibold text-heading">{email}</p>
          <Button onClick={() => { forgetSchoolMe(); window.location.reload(); }}>{t("family.waitCheck")}</Button>
        </div>
      </Card>
      <Card>
        <div className="flex flex-col items-start gap-4">
          <h2 className="text-xl font-semibold text-heading">{t("family.prepTitle")}</h2>
          <p className="text-muted-foreground">{t("family.prepBody")}</p>
          <Button variant="ghost" onClick={onAdd}>{t("family.addChild")}</Button>
        </div>
      </Card>
      <StudyYourself onDone={onDone} />
    </div>
  );
}

function AddChild({ onDone }: { onDone: () => Promise<void> }) {
  const [nickname, setNickname] = useState("");
  const [email, setEmail] = useState("");
  const t = useT();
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
      setError(err instanceof ApiError ? err.message : t("family.addFailed"));
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">{t("family.addChild")}</h2>
        <p className="text-sm text-muted-foreground">
          {t("family.addIntro")}
        </p>
        <Field label={t("family.nickname")} required maxLength={40} value={nickname} onChange={(e) => setNickname(e.target.value)} />
        <CourseSelect value={exam} onChange={setExam} label={t("family.whichTest")} />
        <Field
          label={t("family.theirEmail")}
          type="email"
          hint={t("family.theirEmailHint")}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Field
          label={t("family.birth")}
          type="date"
          hint={t("family.birthHint")}
          value={birth}
          onChange={(e) => setBirth(e.target.value)}
        />
        <label className={birth ? "hidden" : "block"}>
          <span className="mb-1 block text-sm font-medium">{t("family.age")}</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={band} onChange={(e) => setBand(e.target.value)}>
            <option value="13-15">{t("family.age1315")}</option>
            <option value="16-17">{t("family.age1617")}</option>
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium">{t("family.timing")}</span>
          <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={timing} onChange={(e) => setTiming(e.target.value)}>
            <option value="standard">{t("family.timingStandard")}</option>
            <option value="time_and_half">{t("family.timingHalf")}</option>
            <option value="double_time">{t("family.timingDouble")}</option>
          </select>
          <span className="mt-1 block text-sm text-muted-foreground">
            {t("family.timingNote")}
          </span>
        </label>
        <ErrorNote message={error} />
        <Button>{t("family.addChildButton")}</Button>
      </form>
    </Card>
  );
}

/** A parent who wants to study too gets their own profile on the same account. */
function StudyYourself({ onDone }: { onDone: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const t = useT();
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
      setError(err instanceof ApiError ? err.message : t("family.selfFailed"));
    }
  }
  if (!open) {
    return (
      <p className="text-sm text-muted-foreground">
        {t("family.studyToo")}{" "}
        <button onClick={() => setOpen(true)} className="font-semibold text-primary underline">
          {t("family.addOwn")}
        </button>
      </p>
    );
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">{t("family.studyYourself")}</h2>
        <p className="text-sm text-muted-foreground">{t("family.studyYourselfBlurb")}</p>
        <Field label={t("family.callYou")} required maxLength={40} value={nickname} onChange={(e) => setNickname(e.target.value)} />
        <CourseSelect value={exam} onChange={setExam} />
        <ErrorNote message={error} />
        <Button>{t("family.startStudying")}</Button>
      </form>
    </Card>
  );
}
