"use client";

// Grade 12 readiness and STEM pathways as a pupil (or, where the authority allows it, a parent)
// sees them: which standards supervised checks show as secure, what to do next, and what each
// pathway asks for. Published entry requirements sit beside the guidance and are never compared
// with it; nothing here predicts a certificate result or closes a route.

import { useState, type ReactNode } from "react";
import { Btn, Surface } from "@/components/ui/primitives";
import { Tick } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, StandardName, day } from "@/components/rasikh";
import { useSubjectName } from "@/components/subject-picker";
import { camel, type Labels } from "@/lib/rasikh";
import type { Bridge, Catalogue, OwnReadiness, PathwayInfo, Stem, SubjectView } from "@/lib/readiness";

const MAX_INTERESTS = 5;

function Source({ s }: { s: { source: string; url: string | null; verified: boolean } }) {
  const t = useT();
  return (
    <span className="block text-sm text-muted-foreground">
      {s.url ? <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline"><bdi>{s.source}</bdi></a> : <bdi>{s.source}</bdi>}
      {!s.verified && ` · ${t("readiness.notConfirmed")}`}
    </span>
  );
}

export function SubjectReadiness({ s, labels, short }: { s: SubjectView; labels: Labels; short?: boolean }) {
  const t = useT();
  const name = useSubjectName();
  return (
    <div className="flex flex-col gap-1">
      <h3 className="font-semibold text-heading">{name(s.subject)}</h3>
      <p>{t(`readiness.guidance.${camel(s.guidance)}`)}</p>
      <p className="text-sm text-muted-foreground">
        {t("readiness.counts", { secure: s.counts.secure, working: s.counts.working_towards, total: s.standards_in_scope, unchecked: s.counts.not_checked + s.counts.too_few_answers })}
      </p>
      {!short && s.next_steps.length > 0 && (
        <>
          <p className="mt-2 text-sm font-medium text-heading">{t("readiness.next")}</p>
          <ul className="flex flex-col gap-2">
            {s.next_steps.map((n) => (
              <li key={n.standard_id}>
                <StandardName labels={labels} id={n.standard_id} />
                <span className="block text-sm text-muted-foreground">{t(`readiness.why.${camel(n.why)}`)}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export function OwnReadinessView({ r, interests }: { r: OwnReadiness; interests?: ReactNode }) {
  const t = useT();
  const locale = useLocale();
  return (
    <>
      <Note>{t("readiness.note")}</Note>
      {r.placeholder_note && <Note tone="warn">{t("rasikh.placeholderNote")}</Note>}
      <p>{r.track ? t("readiness.yourTrack", { track: t(`readiness.track.${r.track}`) }) : t("readiness.noTrack")}</p>
      {r.subjects.length === 0 ? <Surface className="p-5"><p className="text-muted-foreground">{t("readiness.noStandards")}</p></Surface> : (
        <div className="grid gap-4 md:grid-cols-2">
          {r.subjects.map((s) => <Surface key={s.subject} className="p-5"><SubjectReadiness s={s} labels={r.labels} /></Surface>)}
        </div>
      )}
      {interests}
      {r.interests.map((i) => <PathwayCard key={i.pathway.id} p={i.pathway} bridges={i.bridges} cat={r.catalogue} />)}
      {r.catalogue.certificate.facts.length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("readiness.certificate")}</h2>
          <ul className="flex flex-col gap-3">
            {r.catalogue.certificate.facts.map((f) => <li key={f.id}>{locale === "ar" ? f.text_ar : f.text_en}<Source s={f} /></li>)}
          </ul>
          <p className="mt-3 text-sm text-muted-foreground">{t("readiness.asOf", { date: day(r.catalogue.as_of, locale) })}</p>
        </Surface>
      )}
    </>
  );
}

/** The pupil's own choice of what to read about. It decides nothing. */
export function Interests({ cat, chosen, onSave }: { cat: Catalogue; chosen: string[]; onSave: (ids: string[]) => Promise<boolean> }) {
  const t = useT();
  const locale = useLocale();
  const [ids, setIds] = useState(chosen);
  const [saved, setSaved] = useState(false);
  return (
    <Surface className="p-5">
      <fieldset>
        <legend className="text-xl font-semibold text-heading">{t("readiness.interests")}</legend>
        <p className="mb-2 mt-1 text-sm text-muted-foreground">{t("readiness.interestsHint", { n: MAX_INTERESTS })}</p>
        <div className="grid gap-x-6 sm:grid-cols-2">
          {cat.pathways.map((p) => (
            <Tick key={p.id} label={locale === "ar" ? p.name_ar : p.name_en} checked={ids.includes(p.id)} disabled={!ids.includes(p.id) && ids.length >= MAX_INTERESTS}
              onChange={(on) => { setSaved(false); setIds(on ? [...ids, p.id] : ids.filter((x) => x !== p.id)); }} />
          ))}
        </div>
      </fieldset>
      <div className="mt-3 flex items-center gap-3">
        <Btn onClick={async () => setSaved(await onSave(ids))}>{t("readiness.saveInterests")}</Btn>
        {saved && <span role="status">{t("readiness.saved")}</span>}
      </div>
    </Surface>
  );
}

function PathwayCard({ p, bridges, cat }: { p: PathwayInfo; bridges: Bridge[]; cat: Catalogue }) {
  const t = useT();
  const locale = useLocale();
  const subject = useSubjectName();
  const list = (xs: string[]) => xs.join(t("common.listJoin"));
  const bars = cat.entry_bars.filter((b) => p.entry_bars.includes(b.id));
  return (
    <Surface className="flex flex-col gap-3 p-5">
      <h2 className="text-xl font-semibold text-heading">{locale === "ar" ? p.name_ar : p.name_en}</h2>
      <p>{t("readiness.helps", { subjects: list(p.subjects.map(subject)) })}</p>
      <p>{t("readiness.opensFrom", { tracks: list(p.tracks.map((x) => t(`readiness.track.${x}`))) })}</p>
      {bars.length > 0 && (
        <div>
          <h3 className="font-medium text-heading">{t("readiness.bars")}</h3>
          <ul className="mt-1 flex flex-col gap-3">
            {bars.map((b) => (
              <li key={b.id}>
                <span>{locale === "ar" ? b.body_ar : b.body_en}</span>
                {b.min_school_average !== null && <span>: {t("readiness.average", { n: b.min_school_average })}</span>}
                <span className="block text-sm">{locale === "ar" ? b.other_ar : b.other_en}</span>
                <Source s={b} />
              </li>
            ))}
          </ul>
        </div>
      )}
      <Bridges rows={bridges} />
    </Surface>
  );
}

function Bridges({ rows }: { rows: Bridge[] }) {
  const t = useT();
  const locale = useLocale();
  if (rows.length === 0) return null;
  return (
    <div>
      <h3 className="font-medium text-heading">{t("readiness.bridges")}</h3>
      <ul className="mt-1 flex flex-col gap-3">
        {rows.map((b) => <li key={b.id}><span className="font-medium">{locale === "ar" ? b.name_ar : b.name_en}</span><span className="block">{locale === "ar" ? b.text_ar : b.text_en}</span><Source s={b} /></li>)}
      </ul>
    </div>
  );
}

export function StemView({ s }: { s: Stem }) {
  const t = useT();
  const locale = useLocale();
  const subject = useSubjectName();
  return (
    <Surface className="flex flex-col gap-4 p-5">
      <h2 className="text-xl font-semibold text-heading">{t("readiness.stem")}</h2>
      <p>{locale === "ar" ? s.track_choice_note_ar : s.track_choice_note_en}</p>
      {s.secured_so_far.length > 0 && (
        <ul>{s.secured_so_far.map((x) => <li key={x.subject}>{t("readiness.secured", { subject: subject(x.subject), n: x.secured, total: x.standards_in_grade, grade: x.grade })}</li>)}</ul>
      )}
      <ul className="flex flex-col gap-2">
        {s.pathways.map((p) => (
          <li key={p.id}>
            <span className="font-medium text-heading">{locale === "ar" ? p.name_ar : p.name_en}</span>
            <span className="block text-sm text-muted-foreground">{t("readiness.opensFrom", { tracks: p.tracks.map((x) => t(`readiness.track.${x}`)).join(t("common.listJoin")) })}</span>
          </li>
        ))}
      </ul>
      <Bridges rows={s.bridges} />
    </Surface>
  );
}
