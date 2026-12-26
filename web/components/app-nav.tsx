"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useTabTitle } from "@/components/ui";
import { ArrowLeft, Bell, BookOpen, CalendarDays, Check, ChevronDown, HeartHandshake, Home, MessageCircle, PlayCircle, Plus, School, Target, Timer, UserRound, type LucideIcon } from "lucide-react";
import { ApiError, csrf, post, put, type Student } from "@/lib/api";
import { useMe } from "@/lib/session";
import { studentHref, useCurrentStudent } from "@/lib/current-student";
import { examName, liveExams } from "@/lib/catalogue";
import { switchCourse, useCourse } from "@/components/course";
import { Logo } from "@/components/logo";
import { InstallMenuItem } from "@/components/pwa";
import { forgetDevice } from "@/lib/offline-sync";
import { useT } from "@/components/i18n-provider";
import { staffSchools } from "@/lib/schools";
import { useSchoolMe } from "@/lib/school-me";
import { activeSchoolTab, schoolTabs, usesSchool } from "@/lib/school-nav";
import { RasikhLinks } from "@/components/rasikh-links";
import { CommandBar } from "@/components/command-bar";
import { LanguageSwitch } from "@/components/language-switch";

// Signed-in navigation (docs/product/SITEMAP.md): one level only. Four tabs (Home, Learn, Practice,
// Mock), a bottom bar on phones and in the top header on wider screens. Pages one level down carry
// a back link in their title instead of a second menu. The study plan opens from Home and the
// account menu. All of it hides during a mock (focus mode has its own bars).
// People who use Rasikh through a school get their own four tabs instead (lib/school-nav.ts);
// they see the exam preparation tabs only while they are inside exam preparation.

type Tab = "today" | "learn" | "practice" | "mock";

const TABS: { key: Tab; label: string; icon: LucideIcon; sub: string; chooser: string }[] = [
  { key: "today", label: "nav.home", icon: Home, sub: "", chooser: "/app" },
  { key: "learn", label: "nav.learn", icon: PlayCircle, sub: "/lessons", chooser: "/app/learn" },
  { key: "practice", label: "nav.practice", icon: Target, sub: "/practice", chooser: "/app/practice" },
  { key: "mock", label: "nav.mock", icon: Timer, sub: "/mock", chooser: "/app/exam" },
];

/** Which main tab a signed-in path belongs to. */
export function tabFor(path: string): Tab | null {
  const rest = path.replace(/^\/app\/s\/[^/]+/, "/S");
  if (rest === "/S" || /^\/S\/plan/.test(rest) || path.startsWith("/app/plan")) return "today";
  if (/^\/S\/lessons/.test(rest) || path.startsWith("/app/learn") || path.startsWith("/app/traps")) return "learn";
  if (/^\/S\/(practice|skills|cards|spot|traps)/.test(rest) || path.startsWith("/app/practice")) return "practice";
  if (/^\/S\/mock/.test(rest) || path.startsWith("/app/exam")) return "mock";
  return null;
}

const SCHOOL_ICONS: Record<string, LucideIcon> = {
  today: Home, school: School, timetable: CalendarDays, messages: MessageCircle, learning: BookOpen,
  help: HeartHandshake, child: UserRound, children: UserRound, notices: Bell,
};

type NavTab = { key: string; label: string; icon: LucideIcon; href: string };

/** The tabs for this person on this page; none while we are still asking who they are. */
function useNav(): { home: string; tabs: NavTab[]; active: string | null; school: boolean } {
  const path = usePathname();
  const student = useCurrentStudent();
  const me = useSchoolMe();
  const { me: account } = useMe();
  const prep = tabFor(path);
  if (usesSchool(me) && me && !prep) {
    const tabs = schoolTabs(me);
    return {
      home: "/app/today",
      tabs: tabs.map((x) => ({ key: x.key, label: x.label, icon: SCHOOL_ICONS[x.key], href: x.href })),
      active: activeSchoolTab(tabs, path),
      school: true,
    };
  }
  // Nothing to open yet: still asking, or an account no school has linked and no exam student uses.
  const waiting = (me === undefined || account.students.length === 0) && !prep;
  return {
    home: usesSchool(me) ? "/app/today" : studentHref(student, "", "/app"),
    tabs: waiting ? [] : TABS.map((x) => ({ key: x.key, label: x.label, icon: x.icon, href: studentHref(student, x.sub, x.chooser) })),
    active: prep,
    school: usesSchool(me) || account.students.length === 0,
  };
}

const inExam = (path: string) => path.startsWith("/app/exam/") && !path.endsWith("/report");

async function signOut() {
  try {
    await post("/auth/logout");
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
  }
  csrf.clear();
  forgetDevice(); // offline flashcards and cached files belong to this account only
  window.location.href = "/";
}

export function AppHeader() {
  const path = usePathname();
  const student = useCurrentStudent();
  const t = useT();
  const { home, tabs, active, school } = useNav();
  if (inExam(path)) return null;
  return (
    <header className="sticky top-0 z-30 bg-background/90 px-3 pb-2 pt-3 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 rounded-full bg-[#232323] px-2 text-[#fdf9f0]">
        <a href={home} className="flex items-center gap-2 font-display text-lg" aria-label={t("nav.logoHome", { name: t("common.brandBoth") })}>
          <Logo wordmark="sm" />
        </a>
        <nav aria-label={t("nav.main")} className="hidden items-center gap-1 text-sm font-medium md:flex">
          {tabs.map((tab) => (
            <a
              key={tab.key}
              href={tab.href}
              aria-current={active === tab.key ? "page" : undefined}
              className={`inline-flex min-h-10 items-center gap-1.5 rounded-full px-4 ${active === tab.key ? "bg-primary text-primary-foreground" : "hover:bg-[#333]"}`}
            >
              <tab.icon aria-hidden className="size-4" />
              {t(tab.label)}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-1">
          {/* The command bar (B12): one button in the header, never over the page. Cmd/Ctrl+K too. */}
          <CommandBar />
          {/* WCAG 2.2 SC 3.2.6: help in the same place on every signed-in screen. */}
          <a href={school ? "/help" : "/how-it-works"} className="inline-flex min-h-10 items-center rounded-full px-3 text-sm font-medium hover:bg-[#333]">
            {t("nav.helpShort")}
          </a>
          <AccountMenu student={student} />
        </div>
      </div>
    </header>
  );
}

/** Student switcher, course switcher and account links. <details> keeps it working without extra state. */
function AccountMenu({ student }: { student: Student | null }) {
  const { me } = useMe();
  const t = useT();
  const others = me.students.filter((s) => s.consents.guardian_consent && s.id !== student?.id);
  const parent = me.account_type === "parent";
  const schoolMe = useSchoolMe();
  const throughSchool = usesSchool(schoolMe);
  const school = !!schoolMe && (staffSchools(schoolMe).size > 0 || schoolMe.children.length > 0 || schoolMe.memberships.some((m) => m.role === "authority_admin"));
  // Someone who only uses Rasikh through a school has no exam account to manage or packages to buy.
  const examPrep = me.students.length > 0;
  // The letter and the name on the badge: the exam student's nickname, else the name the school
  // knows this person by. A school pupil's sign-in is a made-up username, not their name.
  const known = student?.nickname ?? schoolMe?.name;
  return (
    <details className="group relative [&_summary::-webkit-details-marker]:hidden">
      <summary className="flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-full border-2 border-primary ps-1 pe-3 text-sm font-medium">
        <span aria-hidden className="grid size-7 place-items-center rounded-full bg-primary font-display text-xs uppercase text-primary-foreground">
          {Array.from(known ?? me.email)[0]}
        </span>
        <span className="max-w-28 truncate">{known ?? t("nav.account")}</span>
        <ChevronDown aria-hidden className="size-4 transition-transform group-open:rotate-180" />
      </summary>
      <div className="absolute end-0 top-12 z-40 max-h-[calc(100dvh-5rem)] w-64 overflow-y-auto overscroll-contain rounded-[var(--radius-lg)] bg-[#232323] p-2 ring-2 ring-hairline">
        {others.length > 0 && (
          <>
            <p className="eyebrow px-4 pb-1 pt-2 text-muted-foreground">{t("nav.switchStudent")}</p>
            <ul>
              {others.map((s) => (
                <li key={s.id}>
                  <a href={`/app/s/${s.id}`} className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{s.nickname}</a>
                </li>
              ))}
            </ul>
            <hr className="my-2 border-hairline" />
          </>
        )}
        {student && <CourseSwitcher student={student} />}
        <LanguageSwitch />
        <hr className="my-2 border-hairline" />
        <ul>
          {student && (
            <li>
              <a href={`/app/s/${student.id}/plan`} className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.studyPlan")}</a>
            </li>
          )}
          {examPrep && (
            <>
              <li>
                <a href="/app" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">
                  {throughSchool ? t("schoolNav.examPrep") : parent ? t("nav.yourFamily") : t("nav.accountSettings")}
                </a>
              </li>
              <li>
                <a href="/app/packages" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.packages")}</a>
              </li>
            </>
          )}
          <li>
            <a href="/app/account" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.security")}</a>
          </li>
          <li>
            <a href="/app/privacy" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.privacy")}</a>
          </li>
          {school && (
            <li>
              <a href="/app/school" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.school")}</a>
            </li>
          )}
          <RasikhLinks />
          {me.role === "admin" && (
            <li>
              <a href="/app/admin" className="flex min-h-11 items-center rounded-full px-4 font-medium text-primary hover:bg-[#333]">{t("nav.admin")}</a>
            </li>
          )}
          {me.role === "admin" && (
            <li>
              <a href="/app/admin/schools" className="flex min-h-11 items-center rounded-full px-4 font-medium text-primary hover:bg-[#333]">{t("staff.schoolsTitle")}</a>
            </li>
          )}
          <li>
            <a href={throughSchool || me.students.length === 0 ? "/help" : "/how-it-works"} className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">{t("nav.help", { name: t("common.brand") })}</a>
          </li>
          <InstallMenuItem />
          <li>
            <button onClick={signOut} className="flex min-h-11 w-full items-center rounded-full px-4 text-start hover:bg-[#333]">
              {t("nav.signOut")}
            </button>
          </li>
        </ul>
        <p className="truncate px-4 pb-1 pt-2 text-xs text-muted-foreground">{me.email}</p>
      </div>
    </details>
  );
}

/**
 * The student's courses (one per exam in content/exams.json). The one on show has a tick; another
 * opens with a tap and is remembered on this device. Live courses the student does not have yet
 * can be added here: opening a course is free, and progress in the others is untouched.
 */
function CourseSwitcher({ student }: { student: Student }) {
  const course = useCourse();
  const { reload } = useMe();
  const t = useT();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const courses = student.exams.length ? student.exams : ["sat"];
  const more = liveExams.filter((e) => !courses.includes(e.id));

  async function add(exam: string) {
    setBusy(exam);
    setError(null);
    try {
      await put(`/students/${student.id}/enrolments`, { exam });
      await reload();
      switchCourse(student.id, exam);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("nav.addCourseFailed"));
      setBusy(null);
    }
  }

  return (
    <>
      <p className="eyebrow px-4 pb-1 pt-2 text-muted-foreground">{t("nav.course")}</p>
      <ul>
        {courses.map((id) => {
          const current = id === course.exam;
          return (
            <li key={id}>
              <button
                type="button"
                onClick={() => !current && switchCourse(student.id, id)}
                aria-current={current ? "true" : undefined}
                className={`flex min-h-11 w-full items-center justify-between rounded-full px-4 text-start ${current ? "font-semibold text-heading" : "hover:bg-[#333]"}`}
              >
                {examName(id)}
                {current && <Check aria-label={t("nav.currentCourse")} className="size-4 text-primary" />}
              </button>
            </li>
          );
        })}
        {more.map((e) => (
          <li key={e.id}>
            <button
              type="button"
              onClick={() => add(e.id)}
              disabled={busy !== null}
              className="flex min-h-11 w-full items-center gap-2 rounded-full px-4 text-start text-muted-foreground hover:bg-[#333] hover:text-heading disabled:opacity-50"
            >
              <Plus aria-hidden className="size-4" />
              {busy === e.id ? t("nav.adding") : t("nav.addCourse", { name: e.name })}
            </button>
          </li>
        ))}
      </ul>
      {error && <p role="alert" className="px-4 pb-1 text-xs text-danger">{error}</p>}
      <hr className="my-2 border-hairline" />
    </>
  );
}

/** Phone bottom bar with the same tabs. */
export function TabBar() {
  const path = usePathname();
  const t = useT();
  const { tabs, active } = useNav();
  if (inExam(path) || tabs.length === 0) return null;
  return (
    <nav
      aria-label={t("nav.tabs")}
      className="fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-20 mx-auto max-w-xl rounded-full bg-[#232323] p-1.5 md:hidden"
    >
      <ul className="flex items-center justify-between gap-0.5">
        {tabs.map(({ key, label, icon: Icon, href }) => (
          <li key={key} className="flex-1">
            <a
              href={href}
              aria-current={active === key ? "page" : undefined}
              className={`flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-full px-1 text-[11px] font-medium transition-colors ${active === key ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-heading"}`}
            >
              <Icon aria-hidden className="size-5" strokeWidth={2} />
              {t(label)}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

/** "Learn / Lesson title" style trail for pages one level down. */
export function Crumbs({ trail }: { trail: { label: string; href?: string }[] }) {
  const t = useT();
  return (
    <nav aria-label={t("nav.breadcrumb")} className="text-sm">
      <ol className="flex flex-wrap items-center gap-1 text-muted-foreground">
        {trail.map((c, i) => (
          <li key={i} className="flex items-center gap-1">
            {i > 0 && <span aria-hidden>/</span>}
            {c.href ? (
              <a href={c.href} className="font-medium text-primary underline-offset-4 hover:underline">{c.label}</a>
            ) : (
              <span aria-current="page" className="text-foreground">{c.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}

/**
 * Page heading with an optional eyebrow and intro line. Pages one level below a tab pass `back`
 * (the tab hub), shown as a back link in place of the eyebrow: the only sub-navigation there is.
 */
export function PageTitle({ eyebrow, back, title, children }: {
  eyebrow?: string;
  back?: { label: string; href: string };
  title: string;
  children?: React.ReactNode;
}) {
  // Each page names its browser tab ("Practice | Rasikh"), so several open tabs can be told apart.
  useTabTitle(title);
  return (
    <div className="flex flex-col gap-2">
      {back ? <BackLink {...back} /> : eyebrow && <p className="eyebrow text-muted-foreground">{eyebrow}</p>}
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {children && <p className="text-muted-foreground">{children}</p>}
    </div>
  );
}

/** "← Practice": back to the tab hub a page sits under. */
export function BackLink({ label, href }: { label: string; href: string }) {
  const t = useT();
  return (
    <a href={href} aria-label={t("nav.backTo", { label })} className="-ms-1 inline-flex min-h-10 w-fit items-center gap-1.5 rounded-full ps-1 pe-3 text-sm font-semibold text-primary hover:bg-card">
      <ArrowLeft aria-hidden className="size-4" />
      {label}
    </a>
  );
}

/**
 * Pages that carry a side tracker get a wider column on laptops. The Learn and Mock hubs are the
 * path itself, so they skip the tracker; their lessons and videos keep it.
 */
const WIDE = /^\/app\/s\/[^/]+\/((lessons|mock)\/.|watch|skills|practice)/;
/** School pages carry tables (timetables, registers, gradebooks), which a narrow column cuts off. */
const ROOMY = /^\/app\/(school|timetable|questions|national|admin)(\/|$)/;

export function AppMain({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const wide = WIDE.test(path);
  const className = `mx-auto min-h-dvh px-4 pb-[calc(9.5rem+env(safe-area-inset-bottom))] pt-4 sm:px-6 md:pb-32 ${wide ? "max-w-3xl lg:max-w-6xl" : ROOMY.test(path) ? "max-w-3xl lg:max-w-5xl" : "max-w-3xl"}`;
  // A running mock draws its own <main> (one per page), so the app's frame stays a plain box there.
  if (inExam(path)) return <div className={className}>{children}</div>;
  return (
    <main id="main" className={className}>
      {children}
    </main>
  );
}
