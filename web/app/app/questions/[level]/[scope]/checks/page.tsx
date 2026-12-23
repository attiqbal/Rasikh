"use client";

// Set up a check: choose the standards and dates, and Rasikh builds two parallel forms from the
// questions kept for checks. A re-check repeats an earlier check for pupils who missed something.
// Teachers then set it for their own class from the class's Learning page.

import { use, useState } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, Tick, useWhen } from "@/components/ui/page";
import { placeLoader, PlaceFrame, StandardChooser, SubjectGrade, useSay } from "@/components/questions/bits";
import { ReadingWeeks } from "@/components/reading-weeks";
import { useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { questionsApi, type Check, type Place } from "@/lib/questions";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

const MAX_QUESTIONS = 30;
const doha = (local: string) => `${local}:00+03:00`;

export default function Checks({ params }: { params: Promise<Place> }) {
  const place = use(params);
  const t = useT();
  const say = useSay();
  const when = useWhen();
  const [refused, setRefused] = useState<string | null>(null);
  const { data, error, reload } = useLoad(async () => {
    const [checks, list] = await Promise.all([questionsApi.checks(place), questionsApi.list(place, { subject: "", grade: "", status: "draft" })]);
    return { checks, leads: list.leads };
  }, [place.scope]);
  async function drop(id: string) {
    setRefused(null);
    try { await questionsApi.drop(place, id); await reload(); } catch (e) { setRefused(say(e)); }
  }
  return (
    <PlaceFrame place={place} tab="checks" title={t("questions.checksTitle")} intro={t("questions.checksIntro")}>
      <ErrorNote message={error ?? refused} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.leads ? <CheckForm place={place} earlier={data.checks.filter((c) => c.kind !== "recheck")} onDone={reload} /> : <p>{t("questions.leadersSetUp")}</p>}
          <h2 className="text-xl font-semibold text-heading">{t("questions.checksMade")}</h2>
          {data.checks.length === 0 && <p className="text-muted-foreground">{t("questions.noChecks")}</p>}
          <ul className="flex flex-col gap-3">
            {data.checks.map((c) => (
              <li key={c.id}>
                <Card>
                  <h3 className="font-semibold text-heading">{t(`rasikh.kind.${camel(c.kind)}`)}: {t(`b7.subjects.${c.subject}`)}, {t("school.gradeShort", { grade: c.grade })}</h3>
                  <p className="mt-1">{t("rasikh.teacher.windowDates", { from: when(c.opens_at, true), to: when(c.closes_at, true) })}</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {[t("questions.checkSize", { n: c.questions, standards: c.standards }), t(c.supervised ? "questions.supervised" : "questions.unsupervised"), c.locked ? t("questions.locked") : ""].filter(Boolean).join(" · ")}
                  </p>
                  {data.leads && new Date(c.opens_at) > new Date() && <Btn tone="danger" className="mt-3" onClick={() => drop(c.id)}>{t("questions.dropCheck")}</Btn>}
                </Card>
              </li>
            ))}
          </ul>
          {data.leads && <ReadingWeeks place={place} />}
        </>
      )}
    </PlaceFrame>
  );
}

function CheckForm({ place, earlier, onDone }: { place: Place; earlier: Check[]; onDone: () => Promise<void> }) {
  const t = useT();
  const say = useSay();
  const when = useWhen();
  const authority = place.level !== "school";
  const start = { kind: "diagnostic" as Check["kind"], subject: "arabic", grade: "1", standards: [] as string[], per: "2", opens: "", closes: "", supervised: true, locked: authority, repeat: "" };
  const [f, setF] = useState(start);
  const [key, setKey] = useState(() => newKey("check"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const set = (p: Partial<typeof f>) => { setDone(false); setF((o) => ({ ...o, ...p })); };
  const again = f.kind === "recheck";
  const per = Number(f.per);
  const max = Math.min(10, Math.floor(MAX_QUESTIONS / per));
  const ready = f.opens && f.closes && f.closes > f.opens && (again ? f.repeat : f.standards.length > 0);

  async function go() {
    setBusy(true); setError(null);
    try {
      await questionsApi.setUp(place, {
        kind: f.kind, standard_ids: again ? [] : f.standards, per_standard: per, opens_at: doha(f.opens), closes_at: doha(f.closes),
        supervised: f.supervised, locked: f.locked, repeat_of: again ? f.repeat : null,
      }, key);
      setF(start); setKey(newKey("check")); setDone(true);
      await onDone();
    } catch (e) { setError(say(e)); } finally { setBusy(false); }
  }

  return (
    <Card>
      <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void go(); }}>
        <h2 className="text-xl font-semibold text-heading">{t("questions.setUp")}</h2>
        <Select label={t("questions.kindLabel")} hint={t(`questions.kindHint.${camel(f.kind)}`)} value={f.kind} onChange={(e) => set({ kind: e.target.value as Check["kind"] })}>
          <option value="diagnostic">{t("rasikh.kind.diagnostic")}</option>
          <option value="recheck">{t("rasikh.kind.recheck")}</option>
          {authority && <option value="check_in">{t("rasikh.kind.checkIn")}</option>}
        </Select>
        {again ? (
          <Select label={t("questions.repeats")} value={f.repeat} onChange={(e) => set({ repeat: e.target.value })}>
            <option value="">{t("questions.chooseCheck")}</option>
            {earlier.map((c) => <option key={c.id} value={c.id}>{`${t(`b7.subjects.${c.subject}`)}, ${t("school.gradeShort", { grade: c.grade })}, ${when(c.opens_at)}`}</option>)}
          </Select>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <SubjectGrade subject={f.subject} grade={f.grade} onSubject={(v) => set({ subject: v, standards: [] })} onGrade={(v) => set({ grade: v, standards: [] })} />
              <Select label={t("questions.perStandard")} value={f.per} onChange={(e) => set({ per: e.target.value, standards: [] })}>
                {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
              </Select>
            </div>
            <p className="text-sm text-muted-foreground">{t("questions.twoForms", { need: per * 2 })}</p>
            <StandardChooser load={placeLoader(place, f.subject, f.grade)} deps={[place.scope, f.subject, f.grade]} chosen={f.standards} onChange={(standards) => set({ standards })} max={max} use="check" need={per * 2} />
          </>
        )}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("questions.opens")} type="datetime-local" required value={f.opens} onChange={(e) => set({ opens: e.target.value })} />
          <Field label={t("questions.closes")} type="datetime-local" required value={f.closes} onChange={(e) => set({ closes: e.target.value })} hint={t("questions.openFor")} />
        </div>
        <Tick label={t("questions.supervisedTick")} checked={f.supervised} onChange={(v) => set({ supervised: v })} />
        {authority && <Tick label={t("questions.lockedTick")} checked={f.locked} onChange={(v) => set({ locked: v })} />}
        <ErrorNote message={error} />
        {done && <p role="status">{t("questions.checkReady")}</p>}
        <Button type="submit" className="w-fit" disabled={busy || !ready}>{t("questions.setUpGo")}</Button>
      </form>
    </Card>
  );
}
