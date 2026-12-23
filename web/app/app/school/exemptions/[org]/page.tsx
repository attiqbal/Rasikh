"use client";

// Pupils exempt from a compulsory subject (B2, MOE-3), for school leaders and admins. No reason is
// asked for or kept (PDPPL Article 16): the ministry's decision holds it.

import { use, useMemo, useState } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Select } from "@/components/ui/page";
import { day } from "@/components/rasikh";
import { PupilSelect, useSaySupport } from "@/components/support/bits";
import { useLocale, useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { schoolYear } from "@/lib/schools";
import { EXEMPT_SUBJECTS, exemptionsApi, type Exemption, type ExemptSubject } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

const years = () => { const y = Number(schoolYear().slice(0, 4)); return [y - 1, y, y + 1].map((n) => `${n}-${n + 1}`); };

export default function Exemptions({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const [year, setYear] = useState(schoolYear());
  const { data, error, reload } = useLoad(() => exemptionsApi.school(org, year), [org, year]);
  const live = (data ?? []).filter((x) => x.status === "granted");
  const gone = (data ?? []).filter((x) => x.status === "withdrawn");
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("exemptions.title")} intro={t("exemptions.intro")} back={{ href: "/app/school", label: t("school.backToSchool") }} />
      <div className="max-w-xs">
        <Select label={t("exemptions.year")} value={year} onChange={(e) => setYear(e.target.value)}>
          {years().map((y) => <option key={y} value={y}>{y}</option>)}
        </Select>
      </div>
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <section aria-labelledby="ex-list" className="flex flex-col gap-3">
            <h2 id="ex-list" className="text-xl font-semibold text-heading">{t("exemptions.list", { n: live.length })}</h2>
            <Card>
              {live.length === 0 ? <p className="text-muted-foreground">{t("exemptions.none")}</p>
                : <ul className="flex flex-col gap-3">{live.map((x) => <Row key={x.id} x={x} reload={reload} />)}</ul>}
            </Card>
            {gone.length > 0 && (
              <details className="rounded-lg bg-card p-5">
                <summary className="min-h-11 cursor-pointer font-semibold text-heading">{t("exemptions.withdrawnList", { n: gone.length })}</summary>
                <ul className="mt-2 flex flex-col gap-1">{gone.map((x) => <li key={x.id}>{x.pupil} · {t(`exemptions.subject.${camel(x.subject)}`)}</li>)}</ul>
              </details>
            )}
          </section>
          <Record key={`${year}-${data.length}`} org={org} year={year} reload={reload} />
        </>
      )}
    </div>
  );
}

function Row({ x, reload }: { x: Exemption; reload: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const say = useSaySupport();
  const [sure, setSure] = useState(false);
  const [error, setError] = useState<string | null>(null);
  return (
    <li className="flex flex-col gap-2 border-b border-border pb-3 last:border-0 last:pb-0">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span>
          <span className="font-semibold text-heading">{x.pupil}</span> · {t(`exemptions.subject.${camel(x.subject)}`)}
          <span className="block text-sm text-muted-foreground">
            {x.ministry_reference && <>{t("exemptions.ref")} <bdi dir="ltr">{x.ministry_reference}</bdi> </>}
            {x.decided_on && t("exemptions.decided", { date: day(x.decided_on, locale) })}
          </span>
        </span>
        {sure ? (
          <span className="flex flex-wrap gap-2">
            <Btn tone="danger" onClick={() => exemptionsApi.withdraw(x.id).then(reload, (e) => setError(say(e)))}>{t("exemptions.withdrawYes")}</Btn>
            <Btn tone="quiet" onClick={() => setSure(false)}>{t("screens.cancel")}</Btn>
          </span>
        ) : <Btn tone="outline" onClick={() => setSure(true)} aria-label={t("exemptions.withdrawOne", { name: x.pupil })}>{t("exemptions.withdraw")}</Btn>}
      </div>
      <ErrorNote message={error} />
    </li>
  );
}

function Record({ org, year, reload }: { org: string; year: string; reload: () => Promise<void> }) {
  const t = useT();
  const say = useSaySupport();
  const [pupil, setPupil] = useState("");
  const [subject, setSubject] = useState<ExemptSubject>("arabic");
  const [ref, setRef] = useState("");
  const [on, setOn] = useState("");
  const [error, setError] = useState<string | null>(null);
  const key = useMemo(() => newKey("exempt"), []);
  async function save() {
    setError(null);
    try {
      // The key changes with the choice, so a second pupil after a refusal is a new request.
      await exemptionsApi.record(pupil, { subject, academic_year: year, ministry_reference: ref.trim() || undefined, decided_on: on || undefined }, `${key}-${subject}-${pupil.slice(0, 8)}`.slice(0, 64));
      await reload();
    } catch (e) { setError(say(e)); }
  }
  return (
    <Card>
      <h2 className="mb-4 text-xl font-semibold text-heading">{t("exemptions.newTitle", { year })}</h2>
      <div className="flex flex-col gap-4">
        <PupilSelect org={org} value={pupil} onChange={setPupil} />
        <Select label={t("exemptions.subjectLabel")} value={subject} onChange={(e) => setSubject(e.target.value as ExemptSubject)}>
          {EXEMPT_SUBJECTS.map((s) => <option key={s} value={s}>{t(`exemptions.subject.${camel(s)}`)}</option>)}
        </Select>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("exemptions.refLabel")} dir="ltr" maxLength={64} value={ref} onChange={(e) => setRef(e.target.value)} />
          <Field label={t("exemptions.onLabel")} type="date" value={on} onChange={(e) => setOn(e.target.value)} />
        </div>
        <p className="text-sm text-muted-foreground">{t("exemptions.noReason")}</p>
        <ErrorNote message={error} />
        <span><Btn disabled={!pupil} onClick={save}>{t("exemptions.record")}</Btn></span>
      </div>
    </Card>
  );
}
