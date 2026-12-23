"use client";

// The school's timetable (Rasikh 2031 B1), for leaders: subjects, the bell schedule, the week
// by class with lessons placed by hand or by the solver (deterministic, clash-free), and the
// weekly minutes against the ministry's rules. Teachers see the same week read-only.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Btn, LiveStatus, Segmented, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { MinutesChecks } from "@/components/minutes-checks";
import { TimetableWeek, subjectName } from "@/components/timetable-week";
import { schoolYear } from "@/lib/schools";
import { bellsByDay, dropTarget, sameEveryDay, weekPeriods, type BellRow } from "@/lib/bells";
import {
  WEEKDAY_KEYS, b1Code, timetableApi,
  type ClassMinutes, type Lesson, type SchoolWeek, type SolveOut, type Subject,
} from "@/lib/timetable";

export default function SchoolTimetable({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const year = schoolYear();
  const [week, setWeek] = useState<SchoolWeek | null>(null);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [minutes, setMinutes] = useState<ClassMinutes[]>([]);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(t("b1.school.title"));

  const fail = useCallback((e: unknown, fallback = "school.saveFailed") => {
    const code = b1Code(e);
    setError(code ? t(`b1.err.${code}`) : t(fallback));
  }, [t]);

  const load = useCallback(async () => {
    try {
      const [w, s] = await Promise.all([timetableApi.school(org, year), timetableApi.subjects(org)]);
      setWeek(w);
      setSubjects(s);
      if (w.can_edit) setMinutes((await timetableApi.minutes(org, year)).classes);
    } catch (e) { fail(e, "school.loadFailed"); }
  }, [org, year, fail]);
  useEffect(() => { void load(); }, [load]);

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try { await action(); await load(); } catch (e) { fail(e); }
  }

  if (!week) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <div>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b1.school.title")}</h1>
        <p className="mt-2 text-muted-foreground">{t("b1.school.year", { year })}</p>
        <div className="mt-3 flex flex-wrap gap-4">
          {week.can_allocate && <Link href={`/app/school/staff-import/${org}`} className="inline-flex min-h-11 items-center underline">{t("b1.import.title")}</Link>}
          {week.can_edit && <Link href={`/app/school/attendance/${org}`} className="inline-flex min-h-11 items-center underline">{t("b1.notices.title")}</Link>}
        </div>
      </div>
      <ErrorNote message={error} />
      {/* The week first once there is one; until then, the steps that make one. */}
      {week.lessons.length > 0 && <Grid week={week} org={org} run={run} />}
      {week.can_edit && <Subjects subjects={subjects} org={org} run={run} />}
      {week.can_edit && <Bells week={week} org={org} year={year} run={run} />}
      {week.lessons.length === 0 && <Grid week={week} org={org} run={run} />}
      {week.can_edit && <Solver org={org} year={year} run={run} onError={fail} />}
      {week.can_edit && minutes.length > 0 && (
        <Surface className="p-6">
          <h2 className="mb-1 font-semibold text-heading">{t("b1.minutes.title")}</h2>
          <p className="mb-3 text-sm text-muted-foreground">{t("b1.minutes.intro")}</p>
          <div className="flex flex-col gap-4">
            {minutes.map((m) => (
              <section key={m.class_id} aria-labelledby={`m-${m.class_id}`}>
                <h3 id={`m-${m.class_id}`} className="mb-1 font-medium text-heading">{m.class_name}</h3>
                <MinutesChecks row={m} />
              </section>
            ))}
          </div>
        </Surface>
      )}
    </div>
  );
}

type Run = (action: () => Promise<unknown>) => Promise<void>;

function Subjects({ subjects, org, run }: { subjects: Subject[]; org: string; run: Run }) {
  const t = useT();
  const locale = useLocale();
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [nameAr, setNameAr] = useState("");
  return (
    <Surface className="p-6">
      <h2 className="mb-3 font-semibold text-heading">{t("b1.school.subjects")}</h2>
      {subjects.length === 0 && <p className="mb-3 text-muted-foreground">{t("b1.school.noSubjects")}</p>}
      <ul className="mb-4 flex flex-wrap gap-2">
        {subjects.map((s) => (
          <li key={s.id} className="inline-flex min-h-11 items-center gap-2 rounded-full border border-border px-3">
            {subjectName(s, locale)}
            <Btn tone="quiet" className="px-2 text-sm underline" aria-label={t("b1.school.archiveSubject", { name: subjectName(s, locale) })}
              onClick={() => run(() => timetableApi.archiveSubject(s.id))}>{t("b1.school.archive")}</Btn>
          </li>
        ))}
      </ul>
      <Btn tone="outline" onClick={() => run(() => timetableApi.addStandardSubjects(org))}>{t("b1.school.addStandard")}</Btn>
      <form className="mt-5 grid gap-3 border-t border-border pt-5 sm:grid-cols-[1fr_1fr_1fr_auto] sm:items-end"
        onSubmit={(e) => { e.preventDefault(); void run(async () => { await timetableApi.addSubject(org, { code, name, name_ar: nameAr || undefined }); setCode(""); setName(""); setNameAr(""); }); }}>
        <Field label={t("b1.school.code")} hint={t("b1.school.codeHint")} required value={code} onChange={(e) => setCode(e.target.value)} dir="ltr" />
        <Field label={t("b1.school.nameEn")} required value={name} onChange={(e) => setName(e.target.value)} dir="ltr" />
        <Field label={t("b1.school.nameAr")} value={nameAr} onChange={(e) => setNameAr(e.target.value)} dir="rtl" />
        <Btn type="submit">{t("b1.school.addSubject")}</Btn>
      </form>
    </Surface>
  );
}

function Bells({ week, org, year, run }: { week: SchoolWeek; org: string; year: string; run: Run }) {
  const t = useT();
  const days = week.school_days;
  const [byDay, setByDay] = useState<Record<number, BellRow[]>>(() => bellsByDay(week.periods, days));
  const [same, setSame] = useState(() => sameEveryDay(byDay, days));
  const [day, setDay] = useState(days[0]);
  const editing = same ? days[0] : day;
  const rows = byDay[editing] ?? [];
  const setRows = (next: BellRow[]) => setByDay({ ...byDay, [editing]: next });
  const set = (i: number, patch: Partial<BellRow>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  function chooseSame(v: "same" | "perDay") {
    if (v === "same") setSame(true);
    else { setByDay(Object.fromEntries(days.map((d) => [d, (same ? byDay[days[0]] : byDay[d]).map((r) => ({ ...r }))]))); setSame(false); }
  }
  function copyToAll() {
    setByDay(Object.fromEntries(days.map((d) => [d, rows.map((r) => ({ ...r }))])));
  }
  return (
    <Surface className="p-6">
      <h2 className="mb-1 font-semibold text-heading">{t("b1.bells.title")}</h2>
      <p className="mb-3 text-sm text-muted-foreground">{t("b1.bells.hint")}</p>
      <div className="mb-4 flex flex-col gap-3">
        <Segmented label={t("b1.bells.pattern")} value={same ? "same" : "perDay"}
          options={[{ value: "same", label: t("b1.bells.sameEveryDay") }, { value: "perDay", label: t("b1.bells.perDay") }]}
          onChange={chooseSame} />
        {!same && (
          <Segmented label={t("b1.bells.day")} value={String(day)}
            options={days.map((d) => ({ value: String(d), label: t(`b1.day.${WEEKDAY_KEYS[d]}`) }))}
            onChange={(v) => setDay(Number(v))} />
        )}
      </div>
      <ol className="flex flex-col gap-2" aria-label={same ? t("b1.bells.sameEveryDay") : t(`b1.day.${WEEKDAY_KEYS[editing]}`)}>
        {rows.map((r, i) => (
          <li key={i} className="grid items-end gap-2 sm:grid-cols-[1fr_8rem_8rem_9rem_auto]">
            <Field label={t("b1.bells.label")} value={r.label} required onChange={(e) => set(i, { label: e.target.value })} />
            <Field label={t("b1.bells.starts")} type="time" value={r.starts_at} required onChange={(e) => set(i, { starts_at: e.target.value })} dir="ltr" />
            <Field label={t("b1.bells.ends")} type="time" value={r.ends_at} required onChange={(e) => set(i, { ends_at: e.target.value })} dir="ltr" />
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.bells.kind")}</span>
              <select value={r.kind} onChange={(e) => set(i, { kind: e.target.value as BellRow["kind"] })} className="min-h-12 w-full rounded-sm border border-border bg-background px-3">
                <option value="lesson">{t("b1.bells.lesson")}</option>
                <option value="break">{t("b1.week.break")}</option>
              </select>
            </label>
            <Btn tone="quiet" className="px-2 underline" onClick={() => setRows(rows.filter((_, j) => j !== i))}>{t("b1.bells.remove")}</Btn>
          </li>
        ))}
      </ol>
      <div className="mt-4 flex flex-wrap gap-3">
        <Btn tone="outline" onClick={() => {
          const last = rows[rows.length - 1];
          setRows([...rows, { label: String(rows.length + 1), starts_at: last?.ends_at ?? "07:30", ends_at: last?.ends_at ?? "08:15", kind: "lesson" }]);
        }}>{t("b1.bells.add")}</Btn>
        {!same && <Btn tone="outline" onClick={copyToAll}>{t("b1.bells.copyToAll", { day: t(`b1.day.${WEEKDAY_KEYS[editing]}`) })}</Btn>}
        <Btn onClick={() => void run(() => timetableApi.setPeriods(org, year, weekPeriods(byDay, days, same)))}>{t("b1.bells.save")}</Btn>
      </div>
    </Surface>
  );
}

function Grid({ week, org, run }: { week: SchoolWeek; org: string; run: Run }) {
  const t = useT();
  const locale = useLocale();
  const [cls, setCls] = useState(week.classes[0]?.id ?? "");
  const [room, setRoom] = useState("");
  const [weekAB, setWeekAB] = useState<"all" | "A" | "B">("all");
  const shown = { ...week, lessons: week.lessons.filter((l) => l.class_id === cls) };
  const allocs = week.allocations.filter((a) => a.class_id === cls);
  const className = week.classes.find((c) => c.id === cls)?.name ?? "";
  const [dragging, setDragging] = useState<Lesson | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const [moved, setMoved] = useState("");
  const lessonPeriods = week.periods.filter((p) => p.kind === "lesson");
  const where = (periodId: string) => {
    const p = week.periods.find((x) => x.id === periodId);
    return p ? t("b1.grid.slot", { day: t(`b1.day.${WEEKDAY_KEYS[p.weekday]}`), period: p.label }) : "";
  };
  function move(l: Lesson, periodId: string) {
    void run(async () => {
      await timetableApi.moveLesson(l.id, periodId);
      setMoved(t("b1.grid.moved", { subject: subjectName(l.subject, locale), to: where(periodId) }));
    });
  }

  function cell(weekday: number, seq: number, here: Lesson[]) {
    const period = week.periods.find((p) => p.weekday === weekday && p.seq === seq);
    const key = `${weekday}-${seq}`;
    const target = dragging ? dropTarget(week.periods, dragging.period_id, weekday, seq) : null;
    return (
      <div className={`flex min-h-11 flex-col gap-1 rounded-md ${over === key && target ? "outline outline-2 outline-primary" : ""}`}
        onDragOver={(e) => { if (target) { e.preventDefault(); setOver(key); } }}
        onDragLeave={() => setOver((o) => (o === key ? null : o))}
        onDrop={(e) => { e.preventDefault(); setOver(null); const l = dragging; setDragging(null); if (l && target) move(l, target); }}>
        {here.map((l) => (
          <span key={l.id} className={`flex flex-wrap items-center gap-1 ${week.can_edit ? "cursor-grab" : ""}`}
            draggable={week.can_edit}
            onDragStart={(e) => { e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", l.id); setDragging(l); }}
            onDragEnd={() => { setDragging(null); setOver(null); }}>
            <span className="font-medium text-heading">{subjectName(l.subject, locale)}</span>
            {l.week !== "all" && <span className="text-xs">{t("b1.week.weekX", { w: l.week })}</span>}
            {l.room && <span className="text-xs text-muted-foreground">{l.room}</span>}
            {week.can_edit && (
              <Btn tone="quiet" className="px-2 text-xs underline"
                aria-label={t("b1.grid.removeLesson", { subject: subjectName(l.subject, locale), day: t(`b1.day.${WEEKDAY_KEYS[weekday]}`), period: period?.label ?? "" })}
                onClick={() => run(() => timetableApi.removeLesson(l.id))}>{t("b1.grid.remove")}</Btn>
            )}
            {week.can_edit && (
              <select aria-label={t("b1.grid.moveLesson", { subject: subjectName(l.subject, locale), from: where(l.period_id) })}
                value="" className="min-h-11 rounded-sm border border-border bg-background px-1 text-xs"
                onChange={(e) => { if (e.target.value) move(l, e.target.value); }}>
                <option value="">{t("b1.grid.moveTo")}</option>
                {lessonPeriods.filter((p) => p.id !== l.period_id).map((p) => <option key={p.id} value={p.id}>{where(p.id)}</option>)}
              </select>
            )}
          </span>
        ))}
        {week.can_edit && period && allocs.length > 0 && (here.length === 0 || (week.two_week && here.every((l) => l.week !== "all"))) && (
          <select aria-label={t("b1.grid.addLesson", { day: t(`b1.day.${WEEKDAY_KEYS[weekday]}`), period: period.label })}
            value="" className="min-h-11 rounded-sm border border-border bg-background px-1 text-xs"
            onChange={(e) => { const a = e.target.value; if (a) void run(() => timetableApi.addLesson(org, { allocation_id: a, period_id: period.id, week: weekAB, room: room || undefined })); }}>
            <option value="">{t("b1.grid.add")}</option>
            {allocs.map((a) => <option key={a.id} value={a.id}>{subjectName(a.subject, locale)}{a.teacher ? ` (${a.teacher})` : ""}</option>)}
          </select>
        )}
      </div>
    );
  }

  return (
    <Surface className="p-6">
      <h2 className="mb-3 font-semibold text-heading">{t("b1.grid.title")}</h2>
      {week.classes.length === 0 ? <p className="text-muted-foreground">{t("b1.grid.noClasses")}</p> : (
        <>
          <div className="mb-4 flex flex-wrap items-end gap-3">
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.grid.class")}</span>
              <select value={cls} onChange={(e) => setCls(e.target.value)} className="min-h-12 rounded-sm border border-border bg-background px-3">
                {week.classes.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            {week.can_edit && <Field label={t("b1.grid.room")} value={room} onChange={(e) => setRoom(e.target.value)} />}
            {week.can_edit && week.two_week && (
              <label className="block">
                <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.grid.which")}</span>
                <select value={weekAB} onChange={(e) => setWeekAB(e.target.value as "all" | "A" | "B")} className="min-h-12 rounded-sm border border-border bg-background px-3">
                  <option value="all">{t("b1.grid.everyWeek")}</option>
                  <option value="A">{t("b1.week.weekX", { w: "A" })}</option>
                  <option value="B">{t("b1.week.weekX", { w: "B" })}</option>
                </select>
              </label>
            )}
          </div>
          {week.can_edit && allocs.length === 0 && <p className="mb-3 text-sm text-muted-foreground">{t("b1.grid.noAllocations")}</p>}
          {week.can_edit && <p className="mb-3 text-sm text-muted-foreground">{t("b1.grid.dragHint")}</p>}
          <LiveStatus>{moved}</LiveStatus>
          <TimetableWeek week={shown} caption={t("b1.overview.weekCaption", { name: className })} cell={cell} />
        </>
      )}
    </Surface>
  );
}

function Solver({ org, year, run, onError }: { org: string; year: string; run: Run; onError: (e: unknown) => void }) {
  const t = useT();
  const locale = useLocale();
  const [preview, setPreview] = useState<SolveOut | null>(null);
  return (
    <Surface className="p-6">
      <h2 className="mb-1 font-semibold text-heading">{t("b1.solver.title")}</h2>
      <p className="mb-3 text-sm text-muted-foreground">{t("b1.solver.hint")}</p>
      <div className="flex flex-wrap gap-3">
        <Btn tone="outline" onClick={async () => { try { setPreview(await timetableApi.solve(org, year, false)); } catch (e) { onError(e); } }}>{t("b1.solver.preview")}</Btn>
        {preview && preview.placed.length > 0 && (
          <Btn onClick={() => run(async () => { await timetableApi.solve(org, year, true); setPreview(null); })}>{t("b1.solver.apply", { count: preview.placed.length })}</Btn>
        )}
      </div>
      {preview && (
        <div role="status" className="mt-4">
          <p>{t("b1.solver.result", { placed: preview.placed.length })}</p>
          {preview.unplaced.length > 0 && (
            <>
              <p className="mt-2 text-danger">{t("b1.solver.unplacedTitle")}</p>
              <ul className="list-inside list-disc">
                {preview.unplaced.map((u) => <li key={u.allocation_id}>{t("b1.solver.unplaced", { cls: u.class_name, subject: subjectName(u.subject, locale), count: u.lessons })}</li>)}
              </ul>
            </>
          )}
        </div>
      )}
    </Surface>
  );
}
