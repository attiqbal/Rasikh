"use client";

import { usePathname } from "next/navigation";
import { CalendarCheck, Check, ChevronDown, Home, PlayCircle, Target, Timer, type LucideIcon } from "lucide-react";
import { ApiError, csrf, post, type Student } from "@/lib/api";
import { useMe } from "@/lib/session";
import { studentHref, useCurrentStudent } from "@/lib/current-student";
import { examName, exams } from "@/lib/catalogue";
import { Logo } from "@/components/logo";

// Signed-in navigation (docs/product/SITEMAP.md): five main tabs (Today, Learn, Practice, Mock,
// Plan), shown as a bottom bar on phones and in the top header on wider screens, plus a pill
// sub-menu inside Learn and Practice. All of it hides during a mock (focus mode has its own bars).

type Tab = "today" | "learn" | "practice" | "mock" | "plan";

const TABS: { key: Tab; label: string; icon: LucideIcon; sub: string; chooser: string }[] = [
  { key: "today", label: "Today", icon: Home, sub: "", chooser: "/app" },
  { key: "learn", label: "Learn", icon: PlayCircle, sub: "/lessons", chooser: "/app/learn" },
  { key: "practice", label: "Practice", icon: Target, sub: "/practice", chooser: "/app/practice" },
  { key: "mock", label: "Mock", icon: Timer, sub: "/mock", chooser: "/app/exam" },
  { key: "plan", label: "Plan", icon: CalendarCheck, sub: "/plan", chooser: "/app/plan" },
];

/** Which main tab a signed-in path belongs to. */
export function tabFor(path: string): Tab | null {
  const rest = path.replace(/^\/app\/s\/[^/]+/, "/S");
  if (rest === "/S") return "today";
  if (/^\/S\/lessons/.test(rest) || path.startsWith("/app/learn") || path.startsWith("/app/traps")) return "learn";
  if (/^\/S\/(practice|skills|cards|spot|traps)/.test(rest) || path.startsWith("/app/practice")) return "practice";
  if (/^\/S\/mock/.test(rest) || path.startsWith("/app/exam")) return "mock";
  if (/^\/S\/plan/.test(rest) || path.startsWith("/app/plan")) return "plan";
  return null;
}

const inExam = (path: string) => path.startsWith("/app/exam/") && !path.endsWith("/report");

async function signOut() {
  try {
    await post("/auth/logout");
  } catch (e) {
    if (!(e instanceof ApiError)) throw e;
  }
  csrf.clear();
  window.location.href = "/";
}

export function AppHeader() {
  const path = usePathname();
  const student = useCurrentStudent();
  if (inExam(path)) return null;
  const active = tabFor(path);
  return (
    <header className="sticky top-0 z-30 bg-background/90 px-3 pb-2 pt-3 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 rounded-full bg-[#232323] px-2 text-[#fdf9f0]">
        <a href={studentHref(student, "", "/app")} className="flex items-center gap-2 font-display text-lg" aria-label="Examutor, Today">
          <Logo wordmark="sm" />
        </a>
        <nav aria-label="Main" className="hidden items-center gap-1 text-sm font-medium md:flex">
          {TABS.map((t) => (
            <a
              key={t.key}
              href={studentHref(student, t.sub, t.chooser)}
              aria-current={active === t.key ? "page" : undefined}
              className={`inline-flex min-h-10 items-center gap-1.5 rounded-full px-4 ${active === t.key ? "bg-primary text-primary-foreground" : "hover:bg-[#333]"}`}
            >
              <t.icon aria-hidden className="size-4" />
              {t.label}
            </a>
          ))}
        </nav>
        <AccountMenu student={student} />
      </div>
    </header>
  );
}

/** Student switcher, course switcher and account links. <details> keeps it working without extra state. */
function AccountMenu({ student }: { student: Student | null }) {
  const { me } = useMe();
  const others = me.students.filter((s) => s.consents.guardian_consent && s.id !== student?.id);
  const parent = me.account_type === "parent";
  return (
    <details className="group relative [&_summary::-webkit-details-marker]:hidden">
      <summary className="flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-full border-2 border-primary pl-1 pr-3 text-sm font-medium">
        <span aria-hidden className="grid size-7 place-items-center rounded-full bg-primary font-display text-xs uppercase text-primary-foreground">
          {(student?.nickname ?? me.email).slice(0, 1)}
        </span>
        <span className="max-w-28 truncate">{student?.nickname ?? "Account"}</span>
        <ChevronDown aria-hidden className="size-4 transition-transform group-open:rotate-180" />
      </summary>
      <div className="absolute right-0 top-12 z-40 w-64 rounded-[var(--radius-lg)] bg-[#232323] p-2 ring-2 ring-hairline">
        {others.length > 0 && (
          <>
            <p className="eyebrow px-4 pb-1 pt-2 text-muted-foreground">Switch student</p>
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
        <ul>
          <li>
            <a href="/app" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">
              {parent ? "Your family" : "Account and settings"}
            </a>
          </li>
          <li>
            <a href="/app/packages" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">Packages and codes</a>
          </li>
          {me.role === "admin" && (
            <li>
              <a href="/app/admin" className="flex min-h-11 items-center rounded-full px-4 font-medium text-primary hover:bg-[#333]">Admin</a>
            </li>
          )}
          <li>
            <a href="/how-it-works" className="flex min-h-11 items-center rounded-full px-4 hover:bg-[#333]">How Examutor works</a>
          </li>
          <li>
            <button onClick={signOut} className="flex min-h-11 w-full items-center rounded-full px-4 text-left hover:bg-[#333]">
              Sign out
            </button>
          </li>
        </ul>
        <p className="truncate px-4 pb-1 pt-2 text-xs text-muted-foreground">{me.email}</p>
      </div>
    </details>
  );
}

/**
 * The student's courses (one per exam in content/exams.json). Everything in the app is the SAT
 * course today; when a second exam goes live this list lets a student move between courses, and
 * "More courses" leads to the public catalogue (docs/architecture/ADDING_AN_EXAM.md).
 */
function CourseSwitcher({ student }: { student: Student }) {
  const courses = student.exams.length ? student.exams : ["sat"];
  const more = exams.some((e) => !courses.includes(e.id));
  return (
    <>
      <p className="eyebrow px-4 pb-1 pt-2 text-muted-foreground">Course</p>
      <ul>
        {courses.map((id, i) => (
          <li key={id}>
            <span className="flex min-h-11 items-center justify-between rounded-full px-4" aria-current={i === 0 ? "true" : undefined}>
              {examName(id)}
              {i === 0 && <Check aria-hidden className="size-4 text-primary" />}
            </span>
          </li>
        ))}
        {more && (
          <li>
            <a href="/courses" className="flex min-h-11 items-center rounded-full px-4 text-muted-foreground hover:bg-[#333]">More courses</a>
          </li>
        )}
      </ul>
      <hr className="my-2 border-hairline" />
    </>
  );
}

/** Phone bottom bar with the same five tabs. */
export function TabBar() {
  const path = usePathname();
  const student = useCurrentStudent();
  if (inExam(path)) return null;
  const active = tabFor(path);
  return (
    <nav
      aria-label="Tabs"
      className="fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-20 mx-auto max-w-xl rounded-full bg-[#232323] p-1.5 md:hidden"
    >
      <ul className="flex items-center justify-between gap-0.5">
        {TABS.map(({ key, label, icon: Icon, sub, chooser }) => (
          <li key={key} className="flex-1">
            <a
              href={studentHref(student, sub, chooser)}
              aria-current={active === key ? "page" : undefined}
              className={`flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-full px-1 text-[11px] font-medium transition-colors ${active === key ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-heading"}`}
            >
              <Icon aria-hidden className="size-5" strokeWidth={2} />
              {label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

// Sub-menus inside a tab. Shown on that tab's own pages, not on a lesson or a running set.
const SUBNAV: Record<"learn" | "practice", { label: string; sub: string | null; href?: string }[]> = {
  learn: [
    { label: "Lessons and videos", sub: "/lessons" },
    { label: "Trap guide", sub: null, href: "/app/traps" },
  ],
  practice: [
    { label: "Start", sub: "/practice" },
    { label: "Skill map", sub: "/skills" },
    { label: "Flashcards", sub: "/cards" },
    { label: "My traps", sub: "/traps" },
    { label: "Spot the trap", sub: "/spot" },
  ],
};

export function SectionNav() {
  const path = usePathname();
  const student = useCurrentStudent();
  const tab = tabFor(path);
  if (tab !== "learn" && tab !== "practice") return null;
  const items = SUBNAV[tab].map((i) => ({ ...i, url: i.href ?? (student && i.sub !== null ? `/app/s/${student.id}${i.sub}` : null) }));
  // Only on the hub pages themselves (exact match), so lessons and running sets stay focused.
  if (!items.some((i) => i.url === path)) return null;
  return (
    <nav aria-label={tab === "learn" ? "Learn" : "Practice"} className="-mx-4 mb-5 overflow-x-auto px-4 sm:-mx-6 sm:px-6">
      <ul className="flex w-max gap-2">
        {items.map((i) =>
          i.url ? (
            <li key={i.label}>
              <a
                href={i.url}
                aria-current={i.url === path ? "page" : undefined}
                className={`inline-flex min-h-10 items-center rounded-full border-2 px-4 text-sm font-medium ${i.url === path ? "border-primary bg-primary text-primary-foreground" : "border-hairline text-heading hover:border-primary"}`}
              >
                {i.label}
              </a>
            </li>
          ) : null,
        )}
      </ul>
    </nav>
  );
}

/** "Learn / Lesson title" style trail for pages one level down. */
export function Crumbs({ trail }: { trail: { label: string; href?: string }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="text-sm">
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

/** Page heading with an optional eyebrow and intro line. */
export function PageTitle({ eyebrow, title, children }: { eyebrow?: string; title: string; children?: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      {eyebrow && <p className="eyebrow text-muted-foreground">{eyebrow}</p>}
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {children && <p className="text-muted-foreground">{children}</p>}
    </div>
  );
}

/** Pages that carry the learning-path tracker get a wider column on laptops for the sidebar. */
const WIDE = /^\/app\/s\/[^/]+\/(lessons|watch|skills|practice|mock)(\/|$)/;

export function AppMain({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const wide = WIDE.test(path);
  return (
    <div className={`mx-auto min-h-dvh px-4 pb-28 pt-4 sm:px-6 md:pb-16 ${wide ? "max-w-3xl lg:max-w-6xl" : "max-w-3xl"}`}>
      {children}
    </div>
  );
}
