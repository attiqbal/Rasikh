"use client";

// A class during a closure (Rasikh 2031, B8), for its teachers: the remote timetable, who has been
// reached today, and printable or offline lesson packs. Reaching a child is about welfare, not
// attendance marks. Built from the B12 components.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { AddSession, ReturnPlan, SessionTools } from "@/components/closure-sessions";
import { RecapEditor } from "@/components/closure-recap";
import { ClassPages } from "@/components/pack-work";
import { schoolsApi, type ClassDetail } from "@/lib/schools";
import { continuityApi, hhmm, span, type Pack, type Reach, type RemoteSession } from "@/lib/continuity";

export default function RemoteClass({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b8.class.title"));
  const [sessions, setSessions] = useState<RemoteSession[] | null>(null);
  const [reach, setReach] = useState<Reach | null>(null);
  const [packs, setPacks] = useState<Pack[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [returning, setReturning] = useState<string | null>(null);
  const [start, end] = span(6);
  // The last week too, so a teacher can add a recap to a lesson already taught (item 34).
  const [since] = span(0, new Date(Date.now() - 7 * 86_400_000));

  const fail = useCallback((e: unknown) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")), [t]);
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  useEffect(() => { schoolsApi.klass(id).then(setKlass, () => setKlass(null)); }, [id]);
  const load = useCallback(() => {
    continuityApi.timetable(id, since, end).then(setSessions, fail);
    continuityApi.reach(id).then(setReach, () => setReach(null));
    continuityApi.closure(id).then((r) => setReturning(r.returning_from ?? null), () => setReturning(null));
    continuityApi.packs(id).then(setPacks, () => setPacks([]));
  }, [id, since, end, fail]);
  useEffect(load, [load]);

  async function contact(pupil: string, outcome: "reached" | "no_answer") {
    setBusy(true);
    try { await continuityApi.contact(id, pupil, outcome); load(); } catch (e) { fail(e); } finally { setBusy(false); }
  }
  async function build(language: "ar" | "en" | "both") {
    setBusy(true);
    try { await continuityApi.buildPack(id, { start, end, language }); load(); } catch (e) { fail(e); } finally { setBusy(false); }
  }
  async function open(pack: string) {
    try { window.open((await continuityApi.packLink(pack)).url, "_blank", "noopener"); } catch (e) { fail(e); }
  }

  if (!sessions) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("b8.class.back")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b8.class.title")}</h1>
      <ErrorNote message={error} />
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.timetable.title")}</h2>
        {sessions.length === 0 ? <p className="text-muted-foreground">{t("b8.timetable.none")}</p> : (
          <ul className="flex flex-col gap-2">
            {sessions.map((s) => (
              <li key={s.id} className="flex flex-wrap items-baseline gap-x-3">
                <span className="font-semibold text-heading">{day(s.day, locale)} {hhmm(s.starts_at, locale)}</span>
                <span>{s.title}</span>
                <span className="text-sm text-muted-foreground">{t(s.mode === "live" ? "b8.mode.live" : "b8.mode.selfPaced")}{s.needs_link ? ` · ${t("b8.timetable.needsLink")}` : ""}</span>
                {s.status === "planned" && new Date(s.ends_at) > new Date() && <SessionTools session={s} onSaved={load} />}
                {s.recap && <p className="basis-full text-sm text-muted-foreground">{s.recap}</p>}
                {new Date(s.starts_at) <= new Date() && (
                  <RecapEditor session={s} classId={id}
                    onSaved={(n) => setSessions((all) => all && all.map((x) => (x.id === n.id ? { ...x, recap: n.recap } : x)))} />
                )}
              </li>
            ))}
          </ul>
        )}
      </Surface>
      {reach?.closure && <AddSession classId={id} onSaved={load} />}
      {returning && <ReturnPlan closure={returning} classId={id} />}
      {reach?.closure && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.reach.title")}</h2>
          <Note>{t("b8.reach.intro")}</Note>
          <ul className="mt-3 flex flex-col gap-2">
            {reach.pupils.map((p) => (
              <li key={p.pupil_id} className="flex flex-wrap items-center gap-3">
                <span className="font-semibold text-heading">{p.name}</span>
                <span className="text-sm text-muted-foreground">
                  {t(`b8.reach.${p.status === "not_yet" ? "notYet" : p.status === "no_answer" ? "noAnswer" : "reached"}`)}
                  {p.needs.length > 0 ? ` · ${p.needs.map((n) => t(`b8.need.${n === "printed_pack" ? "printedPack" : n}`)).join("، ")}` : ""}
                </span>
                {p.status !== "reached" && (
                  <>
                    <Btn tone="outline" disabled={busy} onClick={() => contact(p.pupil_id, "reached")}>{t("b8.reach.markReached")}</Btn>
                    <Btn tone="quiet" disabled={busy} onClick={() => contact(p.pupil_id, "no_answer")}>{t("b8.reach.markNoAnswer")}</Btn>
                  </>
                )}
              </li>
            ))}
          </ul>
        </Surface>
      )}
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.packs.title")}</h2>
        <p className="text-sm text-muted-foreground">{t("b8.packs.intro")}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Btn disabled={busy} onClick={() => build("ar")}>{t("b8.packs.buildAr")}</Btn>
          <Btn tone="quiet" disabled={busy} onClick={() => build("both")}>{t("b8.packs.buildBoth")}</Btn>
        </div>
        <ul className="mt-3 flex flex-col gap-1">
          {packs.map((p) => (
            <li key={p.id}>
              <button type="button" className="min-h-11 underline" onClick={() => open(p.id)}>
                {t("b8.packs.item", { from: day(p.from_day, locale), to: day(p.to_day, locale), n: p.lessons })}
              </button>
              {klass && <ClassPages pack={p.id} pupils={klass.pupils} />}
            </li>
          ))}
        </ul>
      </Surface>
    </div>
  );
}
