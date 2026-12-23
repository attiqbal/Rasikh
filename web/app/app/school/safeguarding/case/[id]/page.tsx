"use client";

// One safeguarding case (Rasikh 2031, B6), for the welfare team and anyone they gave
// need-to-know access to. Opening this page is logged. Notes are never edited: a correction is
// a new note.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Segmented, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { CaseActions } from "@/components/support/case-actions";
import { ClosureFlag } from "@/components/closure-flag";
import { useSaySupport } from "@/components/support/bits";
import { Contacts } from "@/components/support/protection";
import { OUTCOMES, key, safeguardingApi, type Case, type Outcome } from "@/lib/safeguarding";

export default function CasePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b6.case.title"));
  const [c, setC] = useState<Case | null>(null);
  const [error, setError] = useState<string | null>(null);
  const say = useSaySupport();
  const [note, setNote] = useState("");
  const [outcome, setOutcome] = useState<Outcome>("no_further_action");
  useEffect(() => {
    safeguardingApi.case(id).then(setC, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!c) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const act = (p: Promise<Case>) => p.then((x) => { setC(x); setNote(""); setError(null); }, (e) => setError(say(e)));
  const open = c.status !== "closed";

  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-4xl uppercase leading-[0.9]">{c.pupils.map((p) => p.name).join("، ")}</h1>
      <Note>{t("b6.case.logged")}</Note>
      {c.report_now && (
        <div role="alert" className="rounded-lg border-2 border-danger bg-card p-5">
          <p className="font-semibold text-danger">{t("b6.case.reportNow")}</p>
          <Contacts rows={c.contacts} />
        </div>
      )}
      <Surface className="p-5">
        <p className="text-sm text-muted-foreground">
          {t(`b6.category.${key(c.category)}`)} · {t(`b6.urgency.${key(c.urgency)}`)} · {t(`b6.status.${key(c.status)}`)} · {t(`b6.source.${key(c.source)}`)}
        </p>
        <p className="mt-2 whitespace-pre-wrap text-heading">{c.summary}</p>
        {c.excerpt_ref?.kind === "b8.unreached" && <ClosureFlag id={c.excerpt_ref.id} />}
        {c.about_person && <p className="mt-2 text-sm">{t("b6.case.aboutPerson")} <bdi>{c.about_person}</bdi></p>}
      </Surface>
      <Surface className="p-5">
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.case.chronology")}</h2>
        <ol className="flex flex-col gap-2">
          {c.chronology.map((x, i) => (
            <li key={i}>
              <span className="text-sm text-muted-foreground">{day(x.at, locale)} · {t(`b6.action.${key(x.kind)}`)}{x.data?.stage ? `: ${t(`b6.stage.${key(x.data.stage)}`)}` : ""}{x.by ? ` · ${x.by}` : ""}</span>
              {x.note && <p className="whitespace-pre-wrap">{x.note}</p>}
            </li>
          ))}
        </ol>
      </Surface>
      {c.escalations.length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.case.escalations")}</h2>
          <ul className="flex flex-col gap-1">
            {c.escalations.map((e, i) => (
              <li key={i}>
                {day(e.at, locale)} · {t(`b6.to.${key(e.to)}`)}{(e.agency || e.person) && <> · <bdi>{e.agency_key && e.agency_key !== "other" ? t(`protection.agency.${e.agency_key}`) : e.agency ?? e.person}</bdi></>}
                {e.reference && <> · {t("b6.case.reference")} <bdi dir="ltr">{e.reference}</bdi></>}
              </li>
            ))}
          </ul>
        </Surface>
      )}
      {c.other_concerns && c.other_concerns.length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b6.case.other")}</h2>
          <ul>
            {c.other_concerns.map((o) => (
              <li key={o.concern_id}>
                <Link className="underline" href={`/app/school/safeguarding/case/${o.concern_id}`}>
                  {day(o.raised_at, locale)} · {t(`b6.category.${key(o.category)}`)} · {t(`b6.status.${key(o.status)}`)}
                </Link>
              </li>
            ))}
          </ul>
        </Surface>
      )}
      <ErrorNote message={error} />
      {open && (
        <Surface className="p-5">
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.case.addNote")}</span>
            <textarea className="min-h-24 w-full rounded-md border border-border bg-background p-3" value={note} maxLength={4000}
              onChange={(e) => setNote(e.target.value)} />
          </label>
          <div className="mt-3 flex flex-wrap gap-3">
            <Btn disabled={!note.trim()} onClick={() => act(safeguardingApi.note(id, note))}>{t("b6.case.saveNote")}</Btn>
            {c.can_manage && c.status === "new" && (
              <Btn tone="outline" onClick={() => act(safeguardingApi.triage(id, c.category, c.urgency))}>{t("b6.case.triage")}</Btn>
            )}
          </div>
          {c.can_manage && (
            <div className="mt-4 flex flex-wrap items-end gap-3">
              <label className="block">
                <span className="mb-1.5 block text-sm font-medium text-heading">{t("b6.case.outcome")}</span>
                <select className="min-h-12 rounded-sm border border-border bg-background px-3" value={outcome}
                  onChange={(e) => setOutcome(e.target.value as Outcome)}>
                  {OUTCOMES.filter((o) => c.source !== "teacher" || o !== "flag_not_a_concern").map((o) => (
                    <option key={o} value={o}>{t(`b6.outcome.${key(o)}`)}</option>
                  ))}
                </select>
              </label>
              <Btn tone="danger" disabled={!note.trim()} onClick={() => act(safeguardingApi.close(id, outcome, note))}>{t("b6.case.close")}</Btn>
            </div>
          )}
        </Surface>
      )}
      {c.can_manage && <CaseActions key={`${c.status}-${c.escalations.length}`} c={c} onCase={(x) => { setC(x); setError(null); }} />}
    </div>
  );
}
