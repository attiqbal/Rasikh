"use client";

// A pupil's day during a closure (Rasikh 2031, B8): "I'm here today", today's lessons with the
// join button, and lesson packs to work on offline. Works the same with a keyboard, touch or a
// pencil. Built from the B12 components.

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { SendPages } from "@/components/pack-work";
import { continuityApi, hhmm, span, type Need, type Pack, type RemoteSession } from "@/lib/continuity";

/** `pupil` is set when a parent does this for their child. */
export function RemoteDay({ cls, pupil }: { cls: string; pupil?: string }) {
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b8.pupil.title"));
  const [sessions, setSessions] = useState<RemoteSession[] | null>(null);
  const [packs, setPacks] = useState<Pack[]>([]);
  const [here, setHere] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [start, end] = span(0);

  const fail = useCallback((e: unknown) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")), [t]);
  useEffect(() => {
    continuityApi.timetable(cls, start, end, pupil).then(setSessions, fail);
    continuityApi.packs(cls, pupil).then(setPacks, () => setPacks([]));
  }, [cls, pupil, start, end, fail]);

  async function checkIn(need: Need | null) {
    try { await continuityApi.checkIn(need, pupil); setHere(true); } catch (e) { fail(e); }
  }
  async function join(meeting: string) {
    try { window.open((await continuityApi.join(meeting, pupil)).url, "_blank", "noopener"); } catch (e) { fail(e); }
  }
  async function open(pack: string) {
    try { window.open((await continuityApi.packLink(pack, pupil)).url, "_blank", "noopener"); } catch (e) { fail(e); }
  }

  if (!sessions) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b8.pupil.title")}</h1>
      <ErrorNote message={error} />
      <Surface glow className="p-5">
        {here ? <p role="status" className="font-semibold text-heading">{t(pupil ? "b8.pupil.childThanks" : "b8.pupil.thanks")}</p> : (
          <>
            <Btn onClick={() => checkIn(null)}>{t(pupil ? "b8.pupil.childHere" : "b8.pupil.here")}</Btn>
            <p className="mt-3 text-sm text-muted-foreground">{t("b8.pupil.needHelp")}</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {(["device", "internet", "printed_pack"] as Need[]).map((n) => (
                <Btn key={n} tone="outline" onClick={() => checkIn(n)}>{t(`b8.need.${n === "printed_pack" ? "printedPack" : n}`)}</Btn>
              ))}
            </div>
          </>
        )}
      </Surface>
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.pupil.today")}</h2>
        {sessions.length === 0 ? <p className="text-muted-foreground">{t("b8.timetable.none")}</p> : (
          <ul className="flex flex-col gap-3">
            {sessions.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center gap-3">
                <span className="font-semibold text-heading">{hhmm(s.starts_at, locale)}</span>
                <span>{s.title}</span>
                <span className="text-sm text-muted-foreground">{t(s.mode === "live" ? "b8.mode.live" : "b8.mode.selfPaced")}</span>
                {s.meeting_id && <Btn tone="outline" onClick={() => join(s.meeting_id as string)}>{t("b8.pupil.join")}</Btn>}
                {s.explanation_url && <a className="min-h-11 underline" href={s.explanation_url} target="_blank" rel="noopener noreferrer">{t("b8.pupil.watch")}</a>}
                {s.recap && <p className="basis-full text-sm text-muted-foreground">{s.recap}</p>}
              </li>
            ))}
          </ul>
        )}
      </Surface>
      {packs.length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.packs.title")}</h2>
          <p className="text-sm text-muted-foreground">{t("b8.pupil.packsIntro")}</p>
          <ul className="mt-2 flex flex-col gap-1">
            {packs.map((p) => (
              <li key={p.id}>
                <button type="button" className="min-h-11 underline" onClick={() => open(p.id)}>
                  {t("b8.packs.item", { from: day(p.from_day, locale), to: day(p.to_day, locale), n: p.lessons })}
                </button>
                <SendPages pack={p.id} pupil={pupil} />
              </li>
            ))}
          </ul>
        </Surface>
      )}
    </div>
  );
}

/** The way in: shown only on days when the class is learning from home. */
export function RemoteToday({ cls, pupil }: { cls: string; pupil?: string }) {
  const t = useT();
  const [closed, setClosed] = useState(false);
  useEffect(() => { continuityApi.closure(cls, pupil).then((r) => setClosed(r.closure !== null), () => setClosed(false)); }, [cls, pupil]);
  if (!closed) return null;
  return (
    <Surface glow className="p-5">
      <p>{t("b8.pupil.closedToday")}</p>
      <Link href={pupil ? `/app/child/${pupil}/remote/${cls}` : `/app/pupil/remote/${cls}`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b8.pupil.title")}</Link>
    </Surface>
  );
}
