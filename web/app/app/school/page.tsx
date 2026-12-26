"use client";

// School home for school admins, leaders and teachers (Rasikh WS3). Admins run staff and
// classes; leaders see every class; a teacher sees only their own classes. The server decides
// all of this on every call; the page only hides what would be refused.

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Award, Bell, CalendarClock, CalendarDays, ChartNoAxesColumn, ClipboardList, ClipboardPen, CloudRain, FileMinus, Globe, HeartHandshake, KeyRound, Library, ListChecks, Lock, MessageCircle, Plug, Presentation, Scale, Settings, ShieldAlert, ShieldCheck, Users, Video, type LucideIcon } from "lucide-react";
import { Button, Card, ErrorNote, Field, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { LinkRows, LinkTiles } from "@/components/link-tiles";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { staffRows } from "@/lib/school-nav";
import { schoolYear, schoolsApi, staffSchools, type AuthoritySchool, type School, type SchoolClass, type SchoolsMe, type Staff } from "@/lib/schools";
import { gradeYear } from "@/lib/grade";

export default function SchoolHome() {
  const t = useT();
  useTabTitle(t("school.title"));
  const [me, setMe] = useState<SchoolsMe | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.me().then(setMe, (e) => setError(e instanceof ApiError ? e.message : t("school.loadFailed")));
  }, [t]);
  if (error) return <ErrorNote message={error} />;
  if (!me) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const schools = [...staffSchools(me).keys()];
  const authorities = me.memberships.filter((m) => m.role === "authority_admin");
  return (
    <div className="flex flex-col gap-8">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("school.title")}</h1>
      {me.children.length > 0 && <Children me={me} onChange={async () => setMe(await schoolsApi.me())} />}
      {schools.length === 0 && authorities.length === 0 && me.children.length === 0 && <p className="text-muted-foreground">{t("school.noSchool")}</p>}
      {authorities.length > 0 && (
        <section aria-labelledby="authority" className="flex flex-col gap-4">
          <h2 id="authority" className="text-2xl font-semibold text-heading">{t("questions.authority")}</h2>
          {authorities.map((m) => <AuthorityPanel key={m.scope_id} level={m.scope_level} id={m.scope_id} />)}
        </section>
      )}
      {schools.map((id) => <SchoolPanel key={id} orgId={id} />)}
    </div>
  );
}

function Children({ me, onChange }: { me: SchoolsMe; onChange: () => Promise<void> }) {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  async function decide(id: string, give: boolean) {
    setError(null);
    try { await schoolsApi.parentConsent(id, give); await onChange(); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); }
  }
  return (
    <Card>
      <h2 className="mb-2 text-2xl font-semibold text-heading">{t("school.myChildren")}</h2>
      <p className="mb-4 text-sm text-muted-foreground">{t("school.consentExplain")}</p>
      <ul className="flex flex-col gap-3">
        {me.children.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center justify-between gap-3">
            <span>
              <Link href={`/app/child/${c.id}`} className="font-semibold underline">{c.display_name}</Link> · {t("school.gradeShort", { grade: c.grade })}{" "}
              <Link href={`/app/privacy/pupil/${c.id}`} className="text-sm underline">{t("b0.view.link")}</Link>
            </span>
            {c.consent_status === "pending" && (
              <span className="flex gap-2">
                <Button onClick={() => decide(c.id, true)}>{t("school.giveConsent")}</Button>
              </span>
            )}
            {c.consent_status === "given" && (
              <span className="flex items-center gap-3 text-sm">
                {t("school.consentGiven")}
                <Button variant="danger" onClick={() => decide(c.id, false)}>{t("school.withdrawConsent")}</Button>
              </span>
            )}
          </li>
        ))}
      </ul>
      <ErrorNote message={error} />
    </Card>
  );
}

/** What a ministry, region or group runs: its settings, questions, checks and figures, and the
 * schools it covers with counts only. No pupil or member of staff is named to an authority. */
function AuthorityPanel({ level, id }: { level: string; id: string }) {
  const t = useT();
  const locale = useLocale();
  const [schools, setSchools] = useState<AuthoritySchool[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.authoritySchools(id).then((r) => setSchools(r.schools), () => setError(t("school.loadFailed")));
  }, [id, t]);
  const links: [string, string, LucideIcon][] = [
    [`/app/school/settings/${level}/${id}`, "school.settingsAndCalendar", Settings],
    [`/app/questions/${level}/${id}`, "questions.title", ListChecks],
    [`/app/questions/${level}/${id}/checks`, "questions.checksTitle", ClipboardList],
    ["/app/national", "nationalReal.title", Globe],
  ];
  return (
    <>
      <LinkTiles label={t("questions.authority")} tiles={links.map(([href, label, icon]) => ({ href, label: t(label), icon }))} />
      <Card>
        <h3 className="mb-1 font-semibold text-heading">{t("authority.schools", { count: schools?.length ?? 0 })}</h3>
        <p className="mb-3 text-sm text-muted-foreground">{t("authority.schoolsIntro")}</p>
        <ErrorNote message={error} />
        {schools?.length === 0 && <p className="text-muted-foreground">{t("authority.noSchools")}</p>}
        <ul className="flex flex-col divide-y divide-border">
          {(schools ?? []).map((s) => (
            <li key={s.id} className="flex min-h-11 flex-wrap items-center justify-between gap-x-4 py-2">
              <span className="font-medium text-heading">{locale === "ar" && s.name_ar ? s.name_ar : s.name}</span>
              <span className="text-sm text-muted-foreground">
                {t(`school.curriculum.${camel(s.curriculum_type)}`)} · {s.voucher ? t("school.voucherYes") : t("school.voucherNo")} · {t("authority.classes", { count: s.classes })}
              </span>
            </li>
          ))}
        </ul>
      </Card>
    </>
  );
}

function SchoolPanel({ orgId }: { orgId: string }) {
  const t = useT();
  const locale = useLocale();
  const [school, setSchool] = useState<School | null>(null);
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try {
      const [s, c] = await Promise.all([schoolsApi.school(orgId), schoolsApi.classes(orgId)]);
      setSchool(s);
      setClasses(c.classes);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("school.loadFailed"));
    }
  }, [orgId, t]);
  useEffect(() => { void load(); }, [load]);
  if (error) return <ErrorNote message={error} />;
  if (!school) return null;
  const isAdmin = school.my_roles.includes("school_admin");
  const leads = isAdmin || school.my_roles.includes("school_leader");
  const name = locale === "ar" && school.name_ar ? school.name_ar : school.name;
  return (
    <section aria-labelledby={`s-${orgId}`} className="flex flex-col gap-4">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h2 id={`s-${orgId}`} className="text-2xl font-semibold text-heading">{name}</h2>
      </div>
      <p className="text-sm text-muted-foreground">
        {t("school.facts", {
          curriculum: t(`school.curriculum.${camel(school.curriculum_type)}`),
          voucher: school.voucher ? t("school.voucherYes") : t("school.voucherNo"),
          controller: school.data_controller,
        })}
      </p>
      <h3 className="text-xl font-semibold text-heading">{leads ? t("school.allClasses") : t("school.myClasses")}</h3>
      {classes.length === 0 ? (
        <p className="text-muted-foreground">{leads ? t("school.noClassesYet") : t("school.noClassesAssigned")}</p>
      ) : (
        <LinkTiles label={leads ? t("school.allClasses") : t("school.myClasses")} tiles={classes.map((c) => ({
          href: `/app/school/class/${c.id}`, label: c.name, icon: Users, note: gradeYear(t, c.grade, c.academic_year),
        }))} />
      )}
      {isAdmin && (
        <details className="rounded-[var(--radius-lg)] border border-hairline bg-surface-1 px-5">
          <summary className="flex min-h-12 cursor-pointer items-center font-semibold text-primary">{t("school.addClass")}</summary>
          <NewClass orgId={orgId} onDone={load} />
        </details>
      )}
      <SchoolLinks org={orgId} roles={school.my_roles} />
      {leads && <StaffPanel orgId={orgId} canManage={isAdmin} />}
    </section>
  );
}

/** Everything about the school that is not one class, in four plain groups. */
function SchoolLinks({ org, roles }: { org: string; roles: string[] }) {
  const t = useT();
  const is = (...r: string[]) => r.some((x) => roles.includes(x));
  const leads = is("school_admin", "school_leader");
  const teaches = leads || is("teacher"); // the welfare team sees care, not lessons or notices
  const at = (path: string) => `/app/school/${path}/${org}`;
  const groups: [string, [boolean, string, string, LucideIcon][]][] = [
    ["learning", [
      [teaches, at("lessons"), "b2.studio.title", Presentation],
      [teaches, at("library"), "b2.library.title", Library],
      [teaches, `/app/questions/school/${org}`, "questions.title", ListChecks],
      [teaches, at("rubrics"), "rubric.title", Scale],
      [leads, at("reports"), "rasikh.reports.schoolTitle", ChartNoAxesColumn],
      [leads, at("badges"), "badges.title", Award],
    ]],
    ["care", [
      [true, at("safeguarding"), "b6.link", ShieldAlert],
      [true, at("protection"), "protection.title", ShieldCheck],
      [is("school_leader", "welfare_team"), at("welfare"), "rasikh.welfare.title", HeartHandshake],
      [is("school_leader", "welfare_team"), at("plans"), "plans.title", ClipboardList],
      [leads, at("exemptions"), "exemptions.title", FileMinus],
    ]],
    ["families", [
      [teaches, at("notices"), "b5.notices.title", Bell],
      [leads, at("messages"), "b5.threads.schoolTitle", MessageCircle],
      [leads, at("surveys"), "b5.surveys.title", ClipboardPen],
    ]],
    ["running", [
      [true, at("timetable"), "b1.school.title", CalendarDays],
      [is("teacher"), "/app/timetable", "b1.me.title", CalendarClock],
      [teaches, at("live"), "live.connections.title", Video],
      [leads, at("closures"), "b8.closures.title", CloudRain],
      [leads, at("settings/school"), "school.settingsAndCalendar", Settings],
      [leads, at("privacy"), "b0.status.title", Lock],
      [is("school_admin"), at("sign-in"), "b4.adminTitle", KeyRound],
      [is("school_admin"), at("connect"), "connect.title", Plug],
    ]],
  ];
  return (
    <nav aria-label={t("school.nav.label")} className="grid items-start gap-3 sm:grid-cols-2">
      {groups.filter(([, links]) => links.some(([show]) => show)).map(([key, links]) => (
        <LinkRows key={key} title={t(`school.nav.${key}`)}
          rows={links.filter(([show]) => show).map(([, href, label, icon]) => ({ href, label: t(label), icon }))} />
      ))}
    </nav>
  );
}

function NewClass({ orgId, onDone }: { orgId: string; onDone: () => Promise<void> }) {
  const t = useT();
  const [name, setName] = useState("");
  const [grade, setGrade] = useState("1");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await schoolsApi.createClass(orgId, { name, grade: Number(grade), academic_year: schoolYear() });
      setName("");
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("school.saveFailed"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="flex flex-wrap items-end gap-3 pb-5">
      <div className="min-w-40 flex-1"><Field label={t("school.className")} value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} /></div>
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("school.grade")}</span>
        <select value={grade} onChange={(e) => setGrade(e.target.value)} className="min-h-11 rounded-sm border border-border bg-background px-3">
          {Array.from({ length: 13 }, (_, g) => <option key={g} value={g}>{g === 0 ? t("school.kg") : g}</option>)}
        </select>
      </label>
      <Button type="submit" disabled={busy || !name.trim()}>{t("school.addClass")}</Button>
      <div className="w-full"><ErrorNote message={error} /></div>
    </form>
  );
}

const ROLES = ["teacher", "school_leader", "school_admin", "welfare_team"] as const;

function StaffPanel({ orgId, canManage }: { orgId: string; canManage: boolean }) {
  const t = useT();
  const [staff, setStaff] = useState<Staff[]>([]);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<string>("teacher");
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try { setStaff(staffRows((await schoolsApi.staff(orgId)).staff)); } catch (e) { setError(e instanceof ApiError ? e.message : t("school.loadFailed")); }
  }, [orgId, t]);
  useEffect(() => { void load(); }, [load]);
  async function add(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try { await schoolsApi.grantStaff(orgId, email, role, name.trim() || undefined); setEmail(""); setName(""); await load(); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("school.saveFailed")); }
  }
  async function remove(id: string) {
    setError(null);
    try { await schoolsApi.revokeStaff(orgId, id); await load(); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("school.saveFailed")); }
  }
  return (
    <Card>
      <h3 className="mb-3 font-semibold text-heading">{t("school.staff")}</h3>
      <ul className="flex flex-col gap-1">
        {staff.map((s) => (
          <li key={s.membership_id} className="flex min-h-11 items-center justify-between gap-3">
            <span className="min-w-0">
              {s.name && <bdi className="block font-medium text-heading">{s.name}</bdi>}
              <bdi dir="ltr" className={s.name ? "block break-all text-sm text-muted-foreground" : "break-all"}>{s.email}</bdi>
            </span>
            <span className="flex items-center gap-3 text-sm text-muted-foreground">
              {t(`school.role.${camel(s.role)}`)}
              {canManage && (
                <button type="button" onClick={() => remove(s.membership_id)} className="min-h-11 underline">
                  {t("school.remove")}
                </button>
              )}
            </span>
          </li>
        ))}
      </ul>
      {canManage && (
        <form onSubmit={add} className="mt-5 flex flex-wrap items-end gap-3 border-t border-border pt-5">
          <div className="min-w-48 flex-1"><Field label={t("school.staffName")} value={name} onChange={(e) => setName(e.target.value)} maxLength={80} /></div>
          <div className="min-w-48 flex-1"><Field label={t("school.staffEmail")} type="email" dir="ltr" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("school.roleLabel")}</span>
            <select value={role} onChange={(e) => setRole(e.target.value)} className="min-h-11 rounded-sm border border-border bg-background px-3">
              {ROLES.map((r) => <option key={r} value={r}>{t(`school.role.${camel(r)}`)}</option>)}
            </select>
          </label>
          <Button type="submit" disabled={!email}>{t("school.addStaff")}</Button>
          <p className="w-full text-sm text-muted-foreground">{t("school.staffHint")}</p>
        </form>
      )}
      <ErrorNote message={error} />
    </Card>
  );
}
