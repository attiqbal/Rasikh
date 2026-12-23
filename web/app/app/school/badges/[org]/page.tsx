"use client";

// The badges a school gives (Rasikh 2031, B10): one per Qatar standard, named in Arabic and
// English. Leaders define them; class teachers award them for work they checked.

import { use, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, TextArea } from "@/components/ui/page";
import { placeLoader, StandardChooser, SubjectGrade } from "@/components/questions/bits";
import { SwitchedOff, useBadgeName } from "@/components/badges";
import { useT } from "@/components/i18n-provider";
import { useFormSubject } from "@/components/subject-picker";
import { b10Api } from "@/lib/b10";
import type { Counted } from "@/lib/questions";
import { useLoad } from "@/lib/use-load";

export default function SchoolBadges({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const name = useBadgeName();
  const { data, error, act } = useLoad(() => b10Api.achievements(org), [org]);
  const [subject, setSubject] = useFormSubject();
  const [grade, setGrade] = useState("1");
  const [picked, setPicked] = useState<Counted | null>(null);
  const [f, setF] = useState({ name_ar: "", name_en: "", criteria_ar: "", criteria_en: "" });
  async function save(e: FormEvent) {
    e.preventDefault();
    if (!picked?.framework) return;
    const clean = (s: string) => s.trim() || null;
    if (await act(() => b10Api.define(org, { framework_code: picked.framework!, standard_code: picked.code, name_ar: clean(f.name_ar), name_en: clean(f.name_en), criteria_ar: clean(f.criteria_ar), criteria_en: clean(f.criteria_en) }))) {
      setPicked(null);
      setF({ name_ar: "", name_en: "", criteria_ar: "", criteria_en: "" });
    }
  }
  return (
    <div className="flex flex-col gap-6">
      <PageHead back={{ href: "/app/school", label: t("school.backToSchool") }} title={t("badges.title")} intro={t("badges.intro")} />
      <ErrorNote message={error} />
      {data && !data.enabled && <SwitchedOff org={org} />}
      {data && (
        <Card>
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("badges.ours")}</h2>
          {data.achievements.length === 0 ? <p className="text-muted-foreground">{t("badges.noneYet")}</p> : (
            <ul>{data.achievements.map((a) => <li key={a.id} className="flex min-h-11 flex-wrap items-center gap-x-3"><span className="font-semibold text-heading">{name(a)}</span><bdi dir="ltr" className="font-mono text-sm text-muted-foreground">{a.standard_code}</bdi></li>)}</ul>
          )}
        </Card>
      )}
      {data?.enabled && (
        <Card>
          <form onSubmit={save} className="flex flex-col gap-4">
            <h2 className="text-xl font-semibold text-heading">{t("badges.add")}</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <SubjectGrade subject={subject} grade={grade} onSubject={(v) => { setSubject(v); setPicked(null); }} onGrade={(v) => { setGrade(v); setPicked(null); }} />
            </div>
            <StandardChooser load={placeLoader({ level: "school", scope: org }, subject, grade)} deps={[org, subject, grade]} max={1} chosen={picked ? [picked.id] : []} onChange={(ids, rows) => setPicked(rows.find((r) => r.id === ids[0]) ?? null)} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t("badges.nameAr")} dir="rtl" lang="ar" maxLength={200} required={!f.name_en} value={f.name_ar} onChange={(e) => setF({ ...f, name_ar: e.target.value })} />
              <Field label={t("badges.nameEn")} dir="ltr" lang="en" maxLength={200} required={!f.name_ar} value={f.name_en} onChange={(e) => setF({ ...f, name_en: e.target.value })} />
              <TextArea label={t("badges.criteriaAr")} dir="rtl" lang="ar" rows={2} maxLength={1000} value={f.criteria_ar} onChange={(e) => setF({ ...f, criteria_ar: e.target.value })} />
              <TextArea label={t("badges.criteriaEn")} dir="ltr" lang="en" rows={2} maxLength={1000} value={f.criteria_en} onChange={(e) => setF({ ...f, criteria_en: e.target.value })} />
            </div>
            <Btn type="submit" className="self-start" disabled={!picked}>{t("badges.save")}</Btn>
          </form>
        </Card>
      )}
    </div>
  );
}
