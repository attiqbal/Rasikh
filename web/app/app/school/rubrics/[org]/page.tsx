"use client";

// A school's mark schemes (Rasikh B3). A draft can change; once published it never does, and an
// edit makes the next version, so work already set keeps the words it was set with.

import { use, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { Criteria } from "@/components/rubrics";
import { useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { b3Api, type Rubric } from "@/lib/assignments";
import { useLoad } from "@/lib/use-load";

type Row = { code: string; standard_id: string | null; ar: string; en: string; levels: { points: string; ar: string; en: string }[] };
const level = (points: number) => ({ points: String(points), ar: "", en: "" });
const blank = (n: number): Row => ({ code: `c${n}`, standard_id: null, ar: "", en: "", levels: [level(0), level(1), level(2)] });
const rowsOf = (r: Rubric): Row[] => r.criteria.map((c) => ({ code: c.code, standard_id: c.standard_id, ar: c.ar ?? "", en: c.en ?? "", levels: c.levels.map((l) => ({ points: String(l.points), ar: l.ar ?? "", en: l.en ?? "" })) }));

export default function Rubrics({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const { data, error, act } = useLoad(() => b3Api.rubrics(org), [org]);
  const [editing, setEditing] = useState<Rubric | "new" | null>(null);
  // The newest version of each scheme, and the published one behind a newer draft.
  const shown = (data ?? []).filter((r) => !data!.some((o) => o.family_id === r.family_id && o.version > r.version && (o.status === "published" || r.status === "draft")));
  return (
    <div className="flex flex-col gap-6">
      <PageHead back={{ href: "/app/school", label: t("school.backToSchool") }} title={t("rubric.title")} intro={t("rubric.intro")} />
      <ErrorNote message={error} />
      {editing ? <Editor key={editing === "new" ? "new" : editing.id} org={org} rubric={editing === "new" ? null : editing} onCancel={() => setEditing(null)} onSave={async (fn) => { if (await act(fn)) setEditing(null); }} />
        : <Btn className="self-start" onClick={() => setEditing("new")}>{t("rubric.new")}</Btn>}
      {data?.length === 0 && <p className="text-muted-foreground">{t("rubric.noneYet")}</p>}
      {!editing && shown.map((r) => (
        <Card key={r.id}>
          <h2 className="text-xl font-semibold text-heading">{r.title}</h2>
          <p className="text-sm text-muted-foreground">{t(`rubric.status.${r.status}`)} · {t("rubric.points", { n: r.max_points })} · {t("rubric.version", { n: r.version })}</p>
          <Criteria criteria={r.criteria} />
          <div className="mt-2 flex flex-wrap gap-2">
            {r.status === "draft" && <Btn onClick={() => act(() => b3Api.publishRubric(org, r.id))}>{t("rubric.publish")}</Btn>}
            <Btn tone="outline" onClick={() => setEditing(r)}>{t(r.status === "draft" ? "rubric.edit" : "rubric.newVersion")}</Btn>
          </div>
        </Card>
      ))}
    </div>
  );
}

function Editor({ org, rubric, onSave, onCancel }: { org: string; rubric: Rubric | null; onSave: (fn: () => Promise<unknown>) => Promise<void>; onCancel: () => void }) {
  const t = useT();
  const [key] = useState(() => newKey("rubric"));
  const [title, setTitle] = useState(rubric?.title ?? "");
  const [rows, setRows] = useState<Row[]>(rubric ? rowsOf(rubric) : [blank(1)]);
  const set = (i: number, x: Partial<Row>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...x } : r)));
  const setLevel = (i: number, k: number, x: Partial<Row["levels"][number]>) => set(i, { levels: rows[i].levels.map((l, j) => (j === k ? { ...l, ...x } : l)) });
  const clean = (s: string) => s.trim() || null;
  const rising = rows.every((r) => r.levels.every((l, k) => k === 0 || Number(l.points) > Number(r.levels[k - 1].points)));
  const next = () => { let n = rows.length + 1; while (rows.some((r) => r.code === `c${n}`)) n += 1; return n; };
  function save(e: FormEvent) {
    e.preventDefault();
    void onSave(() => b3Api.saveRubric(org, rubric?.id ?? null, {
      title: title.trim(),
      criteria: rows.map((r) => ({ code: r.code, standard_id: r.standard_id, ar: clean(r.ar), en: clean(r.en), levels: r.levels.map((l) => ({ points: Number(l.points), ar: clean(l.ar), en: clean(l.en) })) })),
    }, key));
  }
  return (
    <form onSubmit={save} className="flex flex-col gap-5">
      <Card><Field label={t("rubric.name")} required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} /></Card>
      {rows.map((r, i) => (
        <Card key={r.code}>
          <fieldset className="flex flex-col gap-4">
            <legend className="text-lg font-semibold text-heading">{t("rubric.criterion", { n: i + 1 })}</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={t("rubric.ar")} dir="rtl" lang="ar" maxLength={300} required={!r.en.trim()} value={r.ar} onChange={(e) => set(i, { ar: e.target.value })} />
              <Field label={t("rubric.en")} dir="ltr" lang="en" maxLength={300} required={!r.ar.trim()} value={r.en} onChange={(e) => set(i, { en: e.target.value })} />
            </div>
            {r.levels.map((l, k) => (
              <div key={k} role="group" aria-label={t("rubric.level", { n: k + 1 })} className="grid gap-3 border-t border-hairline pt-3 sm:grid-cols-[6rem_1fr_1fr]">
                <Field label={t("rubric.pts")} type="number" min={0} max={100} required value={l.points} onChange={(e) => setLevel(i, k, { points: e.target.value })} />
                <Field label={t("rubric.levelAr", { n: k + 1 })} dir="rtl" lang="ar" maxLength={300} required={!l.en.trim()} value={l.ar} onChange={(e) => setLevel(i, k, { ar: e.target.value })} />
                <Field label={t("rubric.levelEn", { n: k + 1 })} dir="ltr" lang="en" maxLength={300} required={!l.ar.trim()} value={l.en} onChange={(e) => setLevel(i, k, { en: e.target.value })} />
              </div>
            ))}
            <div className="flex flex-wrap gap-2">
              {r.levels.length < 6 && <Btn tone="outline" onClick={() => set(i, { levels: [...r.levels, level(Number(r.levels.at(-1)!.points) + 1)] })}>{t("rubric.addLevel")}</Btn>}
              {r.levels.length > 2 && <Btn tone="quiet" onClick={() => set(i, { levels: r.levels.slice(0, -1) })}>{t("rubric.dropLevel")}</Btn>}
              {rows.length > 1 && <Btn tone="quiet" onClick={() => setRows(rows.filter((_, j) => j !== i))}>{t("rubric.dropCriterion")}</Btn>}
            </div>
          </fieldset>
        </Card>
      ))}
      {rows.length < 8 && <Btn tone="outline" className="self-start" onClick={() => setRows([...rows, blank(next())])}>{t("rubric.addCriterion")}</Btn>}
      {!rising && <ErrorNote message={t("rubric.rising")} />}
      {rubric?.status === "published" && <p className="text-muted-foreground">{t("rubric.versionNote")}</p>}
      <div className="flex flex-wrap gap-2"><Btn type="submit" disabled={!rising}>{t("rubric.save")}</Btn><Btn tone="quiet" onClick={onCancel}>{t("b7.results.cancel")}</Btn></div>
    </form>
  );
}
