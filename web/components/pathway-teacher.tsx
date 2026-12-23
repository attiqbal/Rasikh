"use client";

// What a teacher decides for one pupil beside their pathway: this week's focus, the Arabic track
// and, for the record, the skills already shown and every change made to the route.

import { useState, type FormEvent } from "react";
import { ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Select, Tick, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { SkillsView } from "@/components/pathway";
import { StandardName } from "@/components/rasikh";
import { b3Api } from "@/lib/assignments";
import { pathwaysApi, type ArabicTrack, type Pathway } from "@/lib/pathways";
import { useLoad } from "@/lib/use-load";

const MAX_FOCUS = 5;

export function FocusCard({ classId, pupil, p }: { classId: string; pupil: string; p: Pathway }) {
  const t = useT();
  const { data, error, act } = useLoad(async () => {
    const focus = await pathwaysApi.focus(classId, pupil, p.subject);
    const beyond = focus.map((f) => f.standard_id).filter((s) => !p.labels[s]);
    return { focus, labels: beyond.length ? { ...p.labels, ...(await b3Api.labels(beyond)) } : p.labels };
  }, [classId, pupil, p.subject]);
  const [chosen, setChosen] = useState<string[] | null>(null);
  if (!data) return <ErrorNote message={error} />;
  const current = data.focus.map((f) => f.standard_id);
  // Steps still open, plus whatever is the focus now (it may come from an earlier grade).
  const options = [...new Set([...current, ...p.steps.filter((s) => s.status !== "secure" && s.status !== "skipped").map((s) => s.standard_id)])];
  return (
    <Surface className="p-5">
      <h3 className="text-xl font-semibold text-heading">{t("pathways.focus.title")}</h3>
      <p className="text-sm text-muted-foreground">{t("pathways.focus.intro", { n: MAX_FOCUS })}</p>
      <ErrorNote message={error} />
      {!chosen ? (
        <>
          {current.length === 0 ? <p className="mt-2">{t("pathways.focus.none")}</p> : (
            <ul className="mt-2 flex flex-col gap-1">{data.focus.map((f) => <li key={f.standard_id}><StandardName labels={data.labels} id={f.standard_id} /> <span className="text-sm text-muted-foreground">{t(f.set_by === "teacher" ? "pathways.focus.byTeacher" : "pathways.focus.byRasikh")}</span></li>)}</ul>
          )}
          <Btn tone="outline" className="mt-3" onClick={() => setChosen(current)}>{t("pathways.focus.change")}</Btn>
        </>
      ) : (
        <form className="mt-2" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await act(() => pathwaysApi.setFocus(classId, pupil, p.subject, chosen))) setChosen(null); }}>
          <fieldset className="max-h-80 overflow-y-auto rounded-md border border-border px-3">
            <legend className="sr-only">{t("pathways.focus.title")}</legend>
            {options.map((s) => (
              <Tick key={s} label={<StandardName labels={data.labels} id={s} />} checked={chosen.includes(s)} disabled={!chosen.includes(s) && chosen.length >= MAX_FOCUS}
                onChange={(on) => setChosen(on ? [...chosen, s] : chosen.filter((x) => x !== s))} />
            ))}
          </fieldset>
          <div className="mt-3 flex gap-2">
            <Btn type="submit">{t("pathways.focus.save")}</Btn>
            <Btn tone="quiet" type="button" onClick={() => setChosen(null)}>{t("common.cancel")}</Btn>
          </div>
        </form>
      )}
    </Surface>
  );
}

export function ArabicTrackCard({ classId, pupil }: { classId: string; pupil: string }) {
  const t = useT();
  const when = useWhen();
  const { data, error, act } = useLoad(() => pathwaysApi.track(classId, pupil), [classId, pupil]);
  const [track, setTrack] = useState<ArabicTrack | null>(null);
  const [reason, setReason] = useState("");
  if (!data) return <ErrorNote message={error} />;
  const offered: ArabicTrack[] = data.offered === "both" ? ["native", "additional"] : [data.offered];
  return (
    <Surface className="p-5">
      <h3 className="text-xl font-semibold text-heading">{t("pathways.track.title")}</h3>
      <ErrorNote message={error} />
      <p className="mt-1">{data.track ? t(`pathways.track.${data.track}`) : t("pathways.track.none")}</p>
      {data.reason && data.set_at && <p className="text-sm text-muted-foreground">{when(data.set_at)} · <bdi>{data.reason}</bdi></p>}
      {track === null ? <Btn tone="outline" className="mt-3" onClick={() => { setTrack(data.track ?? offered[0]); setReason(""); }}>{t("pathways.track.change")}</Btn> : (
        <form className="mt-3 flex flex-wrap items-end gap-3" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await act(() => pathwaysApi.setTrack(classId, pupil, track, reason))) setTrack(null); }}>
          <Select label={t("pathways.track.title")} value={track} onChange={(e) => setTrack(e.target.value as ArabicTrack)}>{offered.map((x) => <option key={x} value={x}>{t(`pathways.track.${x}`)}</option>)}</Select>
          <div className="min-w-60 flex-1"><Field label={t("pathways.track.reason")} required minLength={5} maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} /></div>
          <Btn type="submit">{t("pathways.track.save")}</Btn>
          <Btn tone="quiet" type="button" onClick={() => setTrack(null)}>{t("common.cancel")}</Btn>
        </form>
      )}
    </Surface>
  );
}

/** `stamp` changes when the route is worked out again, so a new change shows at once. */
export function SkillsAndChanges({ classId, pupil, stamp }: { classId: string; pupil: string; stamp: string }) {
  const t = useT();
  const when = useWhen();
  const { data, error } = useLoad(async () => {
    const [skills, changes] = await Promise.all([pathwaysApi.pupilSkills(classId, pupil), pathwaysApi.changes(classId, pupil)]);
    return { skills, changes, labels: changes.length ? await b3Api.labels([...new Set(changes.map((c) => c.standard_id))]) : {} };
  }, [classId, pupil, stamp]);
  if (!data) return <ErrorNote message={error} />;
  return (
    <>
      <SkillsView s={data.skills} />
      {data.changes.length > 0 && (
        <Surface className="p-5">
          <h3 className="mb-2 text-xl font-semibold text-heading">{t("pathways.changes.title")}</h3>
          <ul className="flex flex-col gap-3">
            {data.changes.map((c) => (
              <li key={c.id}>
                <span className="font-medium">{t(`pathways.changes.${c.action}`)}</span>: <StandardName labels={data.labels} id={c.standard_id} />
                <span className="block text-sm text-muted-foreground">{when(c.at, true)}{c.reason && <> · <bdi>{c.reason}</bdi></>}</span>
              </li>
            ))}
          </ul>
        </Surface>
      )}
    </>
  );
}
