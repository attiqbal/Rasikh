"use client";

// Readiness for one class (Rasikh WS6), for its teachers: what most of the class still needs,
// each pupil's guidance in name order (never ranked), and the track each family chose.

import { use, useState, type FormEvent } from "react";
import { ErrorNote, Field } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { PageHead, Select } from "@/components/ui/page";
import { SubjectReadiness } from "@/components/readiness";
import { Note, StandardName } from "@/components/rasikh";
import { useSubjectName } from "@/components/subject-picker";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { readinessApi, TRACKS, type ClassReadiness, type Track, type TrackRow } from "@/lib/readiness";
import { useLoad } from "@/lib/use-load";

export default function ClassReadinessPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(async () => {
    const closed = (e: unknown) => { if (e instanceof ApiError && e.status === 422) return null; throw e; };
    const [view, tracks] = await Promise.all([readinessApi.klass(id).catch(closed), readinessApi.tracks(id)]);
    return { view, tracks };
  }, [id]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("readiness.classTitle")} intro={t("readiness.classIntro")} back={{ href: `/app/school/class/${id}`, label: t("rasikh.teacher.backToClass") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <Tracks rows={data.tracks} onSave={(pupil, track, reason) => act(() => readinessApi.setTrack(id, pupil, track, reason))} />
          {data.view ? <Guidance v={data.view} /> : <Surface className="p-5"><p>{t("readiness.classLater")}</p></Surface>}
        </>
      )}
    </div>
  );
}

function Tracks({ rows, onSave }: { rows: TrackRow[]; onSave: (pupil: string, track: Track, reason: string) => Promise<boolean> }) {
  const t = useT();
  const [open, setOpen] = useState<string | null>(null);
  const [track, setTrack] = useState<Track>("scientific");
  const [reason, setReason] = useState("");
  return (
    <Surface className="p-5">
      <h2 className="text-xl font-semibold text-heading">{t("readiness.tracks")}</h2>
      <p className="mb-2 text-sm text-muted-foreground">{t("readiness.tracksIntro")}</p>
      {rows.length === 0 && <p className="text-muted-foreground">{t("school.noPupils")}</p>}
      <ul className="flex flex-col divide-y divide-border">
        {rows.map((p) => (
          <li key={p.pupil_id} className="py-2">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span><span className="font-medium text-heading">{p.name}</span> <span className="text-sm text-muted-foreground">{p.track ? t(`readiness.track.${p.track}`) : t("readiness.trackNone")}</span></span>
              <Btn tone="quiet" aria-expanded={open === p.pupil_id} aria-label={t("readiness.recordFor", { name: p.name })}
                onClick={() => { setOpen(open === p.pupil_id ? null : p.pupil_id); setTrack(p.track ?? "scientific"); setReason(""); }}>{t("readiness.record")}</Btn>
            </div>
            {open === p.pupil_id && (
              <form className="mt-2 flex flex-wrap items-end gap-3" onSubmit={async (e: FormEvent) => { e.preventDefault(); if (await onSave(p.pupil_id, track, reason)) setOpen(null); }}>
                <Select label={t("readiness.trackLabel")} value={track} onChange={(e) => setTrack(e.target.value as Track)}>{TRACKS.map((x) => <option key={x} value={x}>{t(`readiness.track.${x}`)}</option>)}</Select>
                <div className="min-w-60 flex-1"><Field label={t("readiness.reason")} required minLength={5} maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} /></div>
                <Btn type="submit">{t("readiness.saveTrack")}</Btn>
              </form>
            )}
          </li>
        ))}
      </ul>
    </Surface>
  );
}

function Guidance({ v }: { v: ClassReadiness }) {
  const t = useT();
  const subject = useSubjectName();
  return (
    <>
      <Note>{t("readiness.note")}</Note>
      {v.placeholder_note && <Note tone="warn">{t("rasikh.placeholderNote")}</Note>}
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("readiness.classFocus")}</h2>
        {v.class_focus.length === 0 ? <p className="text-muted-foreground">{t("readiness.classFocusNone")}</p> : (
          <ul className="flex flex-col gap-2">
            {v.class_focus.map((f) => <li key={f.standard_id}>{subject(f.subject)}: <StandardName labels={v.labels} id={f.standard_id} /><span className="block text-sm text-muted-foreground">{t("readiness.pupilsNeed", { n: f.pupils_working_towards })}</span></li>)}
          </ul>
        )}
      </Surface>
      <section className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold text-heading">{t("readiness.pupils")}</h2>
        {v.pupils.map((p) => (
          <details key={p.pupil_id} className="rounded-md border border-border p-4">
            <summary className="min-h-11 cursor-pointer font-medium text-heading">{p.name}</summary>
            <div className="mt-3 grid gap-5 md:grid-cols-2">{p.subjects.map((s) => <SubjectReadiness key={s.subject} s={s} labels={v.labels} />)}</div>
            {p.subjects.length === 0 && <p className="text-muted-foreground">{t("readiness.noStandards")}</p>}
          </details>
        ))}
      </section>
    </>
  );
}
