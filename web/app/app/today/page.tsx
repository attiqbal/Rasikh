"use client";
// Today (B12): one calm screen that shows each person only what matters now. Lessons happening
// now glow; the next few things follow; the rest folds away. No streaks, points or rankings.
// Pupils also get their notebook: a page to write on with the pencil, kept on the device.
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Bell, BookOpen, Camera, ChartNoAxesColumn, ChevronDown, ClipboardList, Clock, Globe, HeartHandshake, Keyboard, ListChecks, MessageCircle, Mic, NotebookPen, PenLine, Settings, Sparkles, Users } from "lucide-react";
import { loadToday, partOfDay, planToday, type Audience, type TodayItem } from "@/lib/today";
import { exampleItems } from "@/lib/today-sources";
import { newInkDocument } from "@/lib/ink";
import { useLiveRefresh } from "@/lib/live-refresh";
import { quietWindow, schoolsApi, staffSchools, type SchoolClass, type SchoolsMe } from "@/lib/schools";
import { displayCombo } from "@/lib/shortcuts";
import { dirFor } from "@/lib/i18n";
import { useLocale, useT } from "@/components/i18n-provider";
import { LinkTiles, type Tile } from "@/components/link-tiles";
import { Kbd, Surface } from "@/components/ui/primitives";
import { usePreferences } from "@/components/ui/preferences";
import { InkCanvas, useInkDraft } from "@/components/ui/ink-canvas";

const INPUT_ICONS = { ink: PenLine, keyboard: Keyboard, voice: Mic, photo: Camera } as const;

function audienceOf(me: SchoolsMe | null): Audience {
  if (!me) return "parent";
  if (staffSchools(me).size > 0) return "staff";
  return me.pupil ? "pupil" : "parent";
}

export default function TodayPage() {
  const t = useT();
  const locale = useLocale();
  const { apple, setGrade, setLargeTypeMaxGrade } = usePreferences();
  const [me, setMe] = useState<SchoolsMe | null>(null);
  const [known, setKnown] = useState(false); // who is reading: until then, nothing is "all done"
  const [items, setItems] = useState<TodayItem[] | null>(null);
  const [missing, setMissing] = useState(false); // a list did not arrive
  const [showLater, setShowLater] = useState(false);
  const [now, setNow] = useState(() => new Date());
  const preview = typeof window !== "undefined" && new URLSearchParams(window.location.search).has("preview");
  const audience = audienceOf(me);

  useEffect(() => {
    schoolsApi.me().then((m) => {
      setMe(m);
      if (m.experience) setLargeTypeMaxGrade(m.experience.large_type_max_grade);
      if (m.pupil) setGrade(m.pupil.grade);
    }).catch(() => setMe(null)).finally(() => setKnown(true));
    const id = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(id);
  }, [setGrade, setLargeTypeMaxGrade]);

  useEffect(() => {
    if (!known) return;
    if (preview) { setItems(exampleItems(audience, new Date())); return; }
    loadToday(audience).then((r) => { setItems(r.items); setMissing(r.failed.length > 0 || !navigator.onLine); }).catch(() => { setItems([]); setMissing(true); });
  }, [audience, preview, known]);

  // Live: new feedback, notices and tasks appear without reloading (item 21). Quietly: a failed
  // refresh keeps what is on screen.
  useLiveRefresh(() => { if (known && !preview) loadToday(audience).then((r) => { setItems(r.items); setMissing(r.failed.length > 0 || !navigator.onLine); }, () => {}); });

  const plan = useMemo(() => planToday(items ?? [], { now, audience, quiet: quietWindow(me?.experience) }), [items, now, audience, me]);
  const name = me?.pupil?.display_name;
  const dateLine = useMemo(() => {
    const tag = locale === "ar" ? "ar-QA" : "en-GB";
    const greg = new Intl.DateTimeFormat(tag, { weekday: "long", day: "numeric", month: "long", timeZone: "Asia/Qatar" }).format(now);
    const hijri = new Intl.DateTimeFormat(`${tag}-u-ca-islamic-umalqura`, { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Qatar" }).format(now);
    return { greg, hijri };
  }, [now, locale]);

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 pb-24">
      <header className="flex flex-col gap-2 pt-2">
        <p className="eyebrow text-muted-foreground">{dateLine.greg} · {dateLine.hijri}</p>
        <h1 className="text-4xl font-semibold leading-tight sm:text-5xl">
          <span className="aurora-text">{t(`b12.today.greeting.${partOfDay(now)}`)}</span>
          {name ? <span className="text-heading">{t("b12.today.comma")}{name}</span> : null}
        </h1>
        <p className="measure text-lg text-muted-foreground">
          {plan.quiet ? t("b12.today.quiet") : items === null ? t("b12.common.loading") : plan.now.length + plan.next.length === 0 ? t(missing ? "b12.today.missing" : "b12.today.clear") : t("b12.today.summary", { n: plan.now.length + plan.next.length, minutes: plan.minutes })}
        </p>
        {preview && <p className="self-start rounded-full bg-warning px-3 py-1 text-sm font-semibold text-background">{t("b12.today.examples")}</p>}
      </header>

      {/* A parent opens Rasikh for their child, often in the evening when Today itself is quiet. */}
      {audience === "parent" && me && me.children.length > 0 && (
        <nav aria-label={t("schoolNav.children")}>
          <ul className="grid gap-3 sm:grid-cols-2">
            {me.children.map((c) => (
              <li key={c.id}>
                <a href={`/app/child/${c.id}`} className="block rounded-[var(--radius-lg)]">
                  <Surface level={1} className="flex items-center justify-between gap-3 p-5">
                    <span>
                      <span className="block text-xl font-semibold text-heading">{c.display_name}</span>
                      <span className="text-sm text-muted-foreground">{t("school.gradeShort", { grade: c.grade })}</span>
                    </span>
                    <ArrowRight aria-hidden className="size-5 text-primary" />
                  </Surface>
                </a>
              </li>
            ))}
          </ul>
        </nav>
      )}

      {/* Phone: one column. Tablet landscape and laptop: today's list beside the notebook. */}
      <div className={`grid gap-6 ${audience === "pupil" ? "lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] landscape:md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]" : ""}`}>
        <section aria-labelledby="b12-today-list" className="flex flex-col gap-3">
          <h2 id="b12-today-list" className="sr-only">{t("b12.today.listTitle")}</h2>
          {plan.now.map((i) => <ItemCard key={`${i.source}:${i.id}`} item={i} now />)}
          {plan.next.map((i) => <ItemCard key={`${i.source}:${i.id}`} item={i} />)}
          {plan.later.length > 0 && (
            <div>
              <button type="button" aria-expanded={showLater} onClick={() => setShowLater((v) => !v)}
                className="target inline-flex items-center gap-2 rounded-full px-3 text-muted-foreground hover:text-heading">
                <ChevronDown aria-hidden className={`size-4 ease-motion transition-transform ${showLater ? "rotate-180" : ""}`} />
                {t("b12.today.later", { n: plan.later.length })}
              </button>
              {showLater && <div className="mt-2 flex flex-col gap-3">{plan.later.map((i) => <ItemCard key={`${i.source}:${i.id}`} item={i} />)}</div>}
            </div>
          )}
          {items !== null && !missing && plan.now.length + plan.next.length === 0 && !plan.quiet && (
            <Surface level={1} className="flex items-center gap-3 p-5 text-muted-foreground">
              <BookOpen aria-hidden className="size-6" />{t("b12.today.nothing")}
            </Surface>
          )}
        </section>

        {audience === "pupil" && <Notebook lang={locale} pupilId={me?.pupil?.id ?? "me"} />}
      </div>
      {me && audience !== "pupil" && <WaysIn me={me} />}
      {audience === "staff" && (
        <p className="hidden flex-wrap items-center gap-2 text-sm text-muted-foreground md:flex">
          {t("b12.today.commandHint")} <Kbd keys={displayCombo("mod+k", apple)} />
        </p>
      )}
    </div>
  );
}

/** Under what is waiting: the places this person opens every day. Staff get their classes, a parent
 * their child's week, and an authority its figures and questions. */
function WaysIn({ me }: { me: SchoolsMe }) {
  const t = useT();
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const schools = useMemo(() => [...staffSchools(me).entries()], [me]);
  const authorities = me.memberships.filter((m) => m.role === "authority_admin");
  const welfare = me.memberships.filter((m) => m.role === "welfare_team");
  const leads = schools.filter(([, roles]) => roles.has("school_leader") || roles.has("school_admin"));
  useEffect(() => {
    void Promise.allSettled(schools.map(([org]) => schoolsApi.classes(org))).then((r) =>
      setClasses(r.flatMap((x) => (x.status === "fulfilled" ? x.value.classes : []))));
  }, [schools]);
  const go: Tile[] = [
    ...me.children.map((c) => ({ href: `/app/child/${c.id}/week`, label: t("today.weekOf", { name: c.display_name }), icon: Sparkles })),
    ...(me.children.length > 0 ? [{ href: "/app/messages", label: t("b5.threads.title"), icon: MessageCircle }] : []),
    ...welfare.map((m) => ({ href: `/app/school/welfare/${m.organisation_id}`, label: t("rasikh.welfare.title"), icon: HeartHandshake })),
    ...leads.flatMap(([org]) => [
      { href: `/app/school/reports/${org}`, label: t("rasikh.reports.schoolTitle"), icon: ChartNoAxesColumn },
      { href: `/app/school/notices/${org}`, label: t("b5.notices.title"), icon: Bell },
    ]),
    ...authorities.flatMap((m) => [
      { href: "/app/national", label: t("nationalReal.title"), icon: Globe },
      { href: `/app/questions/${m.scope_level}/${m.scope_id}`, label: t("questions.title"), icon: ListChecks },
      { href: `/app/questions/${m.scope_level}/${m.scope_id}/checks`, label: t("questions.checksTitle"), icon: ClipboardList },
      { href: `/app/school/settings/${m.scope_level}/${m.scope_id}`, label: t("school.settingsAndCalendar"), icon: Settings },
    ]),
  ];
  return (
    <>
      {classes.length > 0 && (
        <section aria-labelledby="today-classes" className="flex flex-col gap-3">
          <h2 id="today-classes" className="text-xl font-semibold text-heading">{t(leads.length > 0 ? "today.allClasses" : "today.yourClasses")}</h2>
          <LinkTiles label={t("today.yourClasses")} tiles={classes.slice(0, 9).map((c) => ({
            href: `/app/school/class/${c.id}`, label: c.name, icon: Users, note: t("school.gradeShort", { grade: c.grade }),
          }))} />
        </section>
      )}
      {go.length > 0 && (
        <section aria-labelledby="today-go" className="flex flex-col gap-3">
          <h2 id="today-go" className="text-xl font-semibold text-heading">{t("today.shortcuts")}</h2>
          <LinkTiles label={t("today.shortcuts")} tiles={go} />
        </section>
      )}
    </>
  );
}

function ItemCard({ item, now }: { item: TodayItem; now?: boolean }) {
  const t = useT();
  const locale = useLocale();
  const time = item.startsAt ?? item.dueAt;
  const fmt = time ? new Intl.DateTimeFormat(locale === "ar" ? "ar-QA" : "en-GB", { hour: "numeric", minute: "2-digit", timeZone: "Asia/Qatar" }).format(new Date(time)) : null;
  return (
    <a href={item.href} className="group block rounded-[var(--radius-lg)] focus-visible:outline-offset-4">
      <Surface level={now ? 2 : 1} glow={now} className={`b12-enter flex items-center gap-4 p-4 ease-motion transition-transform group-hover:-translate-y-0.5 ${now ? "p-5" : ""}`}>
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {now && <span className="eyebrow text-pulse">{t("b12.today.now")}</span>}
          <span className={`font-semibold text-heading ${now ? "text-xl" : "text-lg"}`}>{t(item.titleKey, { ...item.titleVars, ...Object.fromEntries(Object.entries(item.varKeys ?? {}).map(([k, key]) => [k, t(key)])) })}</span>
          <span className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
            {fmt && <span className="inline-flex items-center gap-1"><Clock aria-hidden className="size-4" />{item.dueAt && !item.startsAt ? t("b12.today.due", { time: fmt }) : fmt}</span>}
            {item.minutes ? <span>{t("b12.today.minutes", { n: item.minutes })}</span> : null}
          </span>
        </div>
        {item.inputs && (
          <span className="flex gap-1 text-muted-foreground" aria-label={t("b12.today.inputs", { list: item.inputs.map((x) => t(`b12.today.input.${x}`)).join(t("b12.today.listSep")) })}>
            {item.inputs.map((x) => { const Icon = INPUT_ICONS[x]; return <Icon key={x} aria-hidden className="size-4" />; })}
          </span>
        )}
      </Surface>
    </a>
  );
}

function Notebook({ lang, pupilId }: { lang: "ar" | "en"; pupilId: string }) {
  const t = useT();
  const [doc, setDoc, savedAt] = useInkDraft(`notebook.${pupilId}`, () =>
    newInkDocument({ id: `notebook-${pupilId}`, width: 1200, height: 1600, dir: dirFor(lang), lang, background: lang === "ar" ? "arabicLines" : "lines" }));
  return (
    <section aria-labelledby="b12-notebook" className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <h2 id="b12-notebook" className="flex items-center gap-2 text-xl font-semibold"><NotebookPen aria-hidden className="size-5" />{t("b12.notebook.title")}</h2>
        <span className="text-sm text-muted-foreground" role="status">{savedAt ? t("b12.notebook.saved") : t("b12.notebook.hint")}</span>
      </div>
      <InkCanvas label={t("b12.notebook.title")} value={doc} onChange={setDoc} height={520} />
    </section>
  );
}
