"use client";

// The lesson studio (Rasikh 2031 B2, item 30): a school's lessons, a new lesson from Qatar
// standards (the starter puts each standard's outcomes into the plan, no AI) or blank, and the
// editor: each part of the lesson template with its guide, teacher notes, what pupils see, check
// questions and approved simulations, in every language of the lesson. Publishing makes a version
// that never changes; editing again starts a new version. The template is a suggestion.

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn, LiveStatus, Segmented } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { useFormSubject } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { TagPicker } from "@/components/tag-picker";
import { camelKey } from "@/lib/ai";
import {
  draftOf, studioApi,
  type Bi, type Draft, type LessonTemplate, type LessonVersionView, type PickableStandard,
  type StudioLesson, type StudioSection, type StudioSimulation,
} from "@/lib/lessons";

export const LESSON_SUBJECTS = ["arabic", "islamic", "qatar_history", "english", "maths", "science", "computing"] as const;
type Lang = "ar" | "en" | "both";
const langsOf = (l: Lang): ("ar" | "en")[] => (l === "both" ? ["ar", "en"] : [l]);

function useFail() {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  const fail = useCallback((e: unknown) => setError(e instanceof ApiError && e.status === 422 && typeof e.message === "string" ? e.message : t("rasikh.saveFailed")), [t]);
  return { error, setError, fail };
}

// ---- standards picker --------------------------------------------------------------------------

export function StandardsPicker({ org, subject, grade, chosen, onChange, max = 5 }: {
  org: string; subject: string; grade: number; chosen: string[]; onChange: (ids: string[]) => void; max?: number;
}) {
  const t = useT();
  const locale = useLocale();
  const [rows, setRows] = useState<PickableStandard[] | null>(null);
  const [q, setQ] = useState("");
  useEffect(() => { setRows(null); studioApi.standards(org, subject, grade).then(setRows, () => setRows([])); }, [org, subject, grade]);
  const shown = (rows ?? []).filter((s) => !q || `${s.code} ${s.text_ar ?? ""} ${s.text_en ?? ""}`.toLowerCase().includes(q.toLowerCase()));
  const text = (s: PickableStandard) => (locale === "en" ? s.text_en || s.text_ar : s.text_ar || s.text_en) ?? "";
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium text-heading">{t("b2.studio.standards", { n: chosen.length, max })}</legend>
      {rows === null ? <p className="text-sm text-muted-foreground">{t("common.loading")}</p>
        : rows.length === 0 ? <p className="text-sm text-muted-foreground">{t("b2.studio.noStandards")}</p> : (
          <>
            <Field label={t("b2.studio.findStandard")} value={q} onChange={(e) => setQ(e.target.value)} />
            <ul className="max-h-72 overflow-y-auto rounded-md border border-border p-2">
              {shown.slice(0, 200).map((s) => {
                const on = chosen.includes(s.id);
                return (
                  <li key={s.id}>
                    <label className="flex min-h-11 items-start gap-2 py-1">
                      <input type="checkbox" className="mt-1 size-5" checked={on} disabled={!on && chosen.length >= max}
                        onChange={() => onChange(on ? chosen.filter((x) => x !== s.id) : [...chosen, s.id])} />
                      <span><span dir="ltr" className="font-mono text-xs text-muted-foreground">{s.code}</span> {text(s)}
                        {s.provenance === "placeholder" && <span className="ms-1 text-xs text-muted-foreground">({t("b2.studio.placeholder")})</span>}</span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </>
        )}
    </fieldset>
  );
}

// ---- the school's lessons and a new lesson ------------------------------------------------------

export function LessonList({ org }: { org: string }) {
  const t = useT();
  const [mine, setMine] = useState(false);
  const [rows, setRows] = useState<StudioLesson[] | null>(null);
  const { error, setError, fail } = useFail();
  useEffect(() => { setRows(null); studioApi.lessons(org, mine).then(setRows, () => setError(t("rasikh.loadFailed"))); }, [org, mine, t, setError]);
  return (
    <div className="flex flex-col gap-8">
      <NewLesson org={org} onError={fail} />
      <section aria-labelledby="lessons-list" className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="lessons-list" className="text-2xl font-semibold text-heading">{t("b2.studio.listTitle")}</h2>
          <Segmented label={t("b2.studio.whose")} value={mine ? "mine" : "all"}
            options={[{ value: "all", label: t("b2.studio.all") }, { value: "mine", label: t("b2.studio.mine") }]}
            onChange={(v) => setMine(v === "mine")} />
        </div>
        <ErrorNote message={error} />
        {!rows ? <p className="text-muted-foreground">{t("common.loading")}</p>
          : rows.length === 0 ? <p className="text-muted-foreground">{t("b2.studio.none")}</p> : (
            <ul className="flex flex-col gap-2">
              {rows.filter((r) => !r.archived).map((r) => (
                <li key={r.id}>
                  <Link href={`/app/school/lessons/${org}/${r.id}`} className="flex min-h-11 flex-wrap items-center justify-between gap-2 rounded-sm border border-border px-4 py-2 hover:bg-surface-2">
                    <span className="font-medium text-heading">{r.title}</span>
                    <span className="text-sm text-muted-foreground">
                      {t(`b7.subjects.${camelKey(r.subject)}`)} · {t("b2.studio.grade", { g: r.grade })} · {r.published_version
                        ? t("b2.studio.publishedV", { v: r.published_version }) : t("b2.studio.draftOnly")}
                      {r.latest_version !== r.published_version && r.published_version ? ` · ${t("b2.studio.draftV", { v: r.latest_version })}` : ""}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
      </section>
    </div>
  );
}

function NewLesson({ org, onError }: { org: string; onError: (e: unknown) => void }) {
  const t = useT();
  const locale = useLocale();
  const [subject, setSubject] = useFormSubject();
  const [grade, setGrade] = useState(5);
  const [language, setLanguage] = useState<Lang>(locale === "en" ? "en" : "ar");
  const [template, setTemplate] = useState<"rosenshine-v1" | "free-v1">("rosenshine-v1");
  const [chosen, setChosen] = useState<string[]>([]);
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => setChosen([]), [subject, grade]);

  async function start(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      let made: LessonVersionView;
      if (chosen.length) {
        const s = await studioApi.starter(chosen, language, template);
        const draft: Draft = { title: title || s.title, language, template, sections: s.sections, standard_ids: s.standard_ids, cross_tags: s.cross_tag_codes };
        made = await studioApi.create(org, { subject, grade, title: draft.title, language, template, draft, from_starter: true });
      } else {
        made = await studioApi.create(org, { subject, grade, title, language, template });
      }
      window.location.assign(`/app/school/lessons/${org}/${made.lesson_id}`);
    } catch (err) { onError(err); setBusy(false); }
  }

  return (
    <section aria-labelledby="new-lesson">
      <Card>
        <h2 id="new-lesson" className="mb-1 text-2xl font-semibold text-heading">{t("b2.studio.newTitle")}</h2>
        <p className="mb-4 text-sm text-muted-foreground">{t("b2.studio.newIntro")}</p>
        <form onSubmit={start} className="flex flex-col gap-4">
          <div className="flex flex-wrap items-end gap-4">
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-medium text-heading">{t("b2.studio.subject")}</span>
              <select value={subject} onChange={(e) => setSubject(e.target.value)} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
                {LESSON_SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${camelKey(s)}`)}</option>)}
              </select>
            </label>
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-medium text-heading">{t("b2.studio.gradeLabel")}</span>
              <select value={grade} onChange={(e) => setGrade(Number(e.target.value))} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
                {Array.from({ length: 13 }, (_, g) => <option key={g} value={g}>{g === 0 ? t("b2.studio.kg") : g}</option>)}
              </select>
            </label>
            <Segmented label={t("b2.studio.language")} value={language}
              options={[{ value: "ar", label: t("b9.copilot.arabic") }, { value: "en", label: t("b9.copilot.english") }, { value: "both", label: t("b2.studio.both") }]}
              onChange={setLanguage} />
            <Segmented label={t("b2.studio.template")} value={template}
              options={[{ value: "rosenshine-v1", label: t("b2.studio.rosenshine") }, { value: "free-v1", label: t("b2.studio.free") }]}
              onChange={setTemplate} />
          </div>
          <StandardsPicker org={org} subject={subject} grade={grade} chosen={chosen} onChange={setChosen} />
          <Field label={t("b2.studio.titleLabel")} hint={chosen.length ? t("b2.studio.titleFromStandard") : undefined}
            required={!chosen.length} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
          <Btn type="submit" disabled={busy} className="w-fit">{t(chosen.length ? "b2.studio.startFromStandards" : "b2.studio.startBlank")}</Btn>
        </form>
      </Card>
    </section>
  );
}

// ---- the editor ------------------------------------------------------------------------------

export function LessonEditor({ org, lessonId }: { org: string; lessonId: string }) {
  const t = useT();
  const locale = useLocale();
  const [view, setView] = useState<LessonVersionView | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [templates, setTemplates] = useState<LessonTemplate[]>([]);
  const [versions, setVersions] = useState<{ version: number; status: string; published_at: string | null }[]>([]);
  const [status, setStatus] = useState("");
  const [dirty, setDirty] = useState(false);
  const { error, setError, fail } = useFail();

  const show = useCallback((v: LessonVersionView) => { setView(v); setDraft(draftOf(v)); setDirty(false); }, []);
  const load = useCallback((version?: number) => {
    studioApi.view(lessonId, version).then(show, () => setError(t("rasikh.loadFailed")));
    studioApi.versions(lessonId).then(setVersions, () => setVersions([]));
  }, [lessonId, show, setError, t]);
  useEffect(() => { load(); studioApi.templates().then(setTemplates, () => setTemplates([])); }, [load]);

  const tpl = useMemo(() => templates.find((x) => x.version === (draft?.template ?? "free-v1")), [templates, draft?.template]);
  if (!view || !draft) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const editable = view.status === "draft";
  const langs = langsOf(draft.language);
  const edit = (patch: Partial<Draft>) => { setDraft({ ...draft, ...patch }); setDirty(true); };
  const section = (code: string): StudioSection => draft.sections.find((s) => s.code === code) ?? { code };
  const setSection = (code: string, patch: Partial<StudioSection>) => {
    const have = draft.sections.some((s) => s.code === code);
    edit({ sections: have ? draft.sections.map((s) => (s.code === code ? { ...s, ...patch } : s)) : [...draft.sections, { code, ...patch }] });
  };

  async function act(fn: () => Promise<LessonVersionView>, ok: string) {
    setError(null);
    try { show(await fn()); setStatus(ok); studioApi.versions(lessonId).then(setVersions, () => undefined); }
    catch (e) { fail(e); }
  }

  const sectionCodes = tpl ? tpl.sections : [];
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/lessons/${org}`} className="w-fit text-sm underline">{t("b2.studio.back")}</Link>
      <div>
        <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{draft.title || t("b2.studio.untitled")}</h1>
        <p className="mt-2 text-muted-foreground">
          {t(`b7.subjects.${camelKey(view.subject)}`)} · {t("b2.studio.grade", { g: view.grade })} · {t("b2.studio.versionStatus", { v: view.version, status: t(`b2.studio.status.${view.status}`) })}
          {view.drafted_by === "starter" && ` · ${t("b2.studio.fromStarter")}`}
        </p>
      </div>
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>

      <Card>
        <div className="grid gap-4 sm:grid-cols-[2fr_1fr]">
          <Field label={t("b2.studio.titleLabel")} disabled={!editable} required maxLength={200} value={draft.title} onChange={(e) => edit({ title: e.target.value })} />
          <Field label={t("b2.studio.duration")} disabled={!editable} type="number" min={5} max={240} value={draft.duration_minutes ?? ""}
            onChange={(e) => edit({ duration_minutes: e.target.value ? Number(e.target.value) : null })} />
        </div>
        <div className="mt-4">
          <Segmented label={t("b2.studio.language")} value={draft.language}
            options={[{ value: "ar", label: t("b9.copilot.arabic") }, { value: "en", label: t("b9.copilot.english") }, { value: "both", label: t("b2.studio.both") }]}
            onChange={(v) => { if (editable) edit({ language: v }); }} />
        </div>
        {tpl && <p className="mt-3 text-xs text-muted-foreground">{t("b2.teacher.templateNote")}</p>}
      </Card>

      <Card>
        {editable ? (
          <StandardsPicker org={org} subject={view.subject} grade={view.grade} chosen={draft.standard_ids} max={20}
            onChange={(ids) => edit({ standard_ids: ids })} />
        ) : (
          <>
            <h2 className="mb-2 font-semibold text-heading">{t("b2.studio.standards", { n: view.standards.length, max: 20 })}</h2>
            <ul className="text-sm">{view.standards.map((s) => <li key={s.id}><span dir="ltr" className="font-mono text-xs">{s.code}</span> {locale === "en" ? s.text_en ?? s.text_ar : s.text_ar ?? s.text_en}</li>)}</ul>
          </>
        )}
      </Card>

      <Card>
        {editable ? <TagPicker chosen={draft.cross_tags} onChange={(cross_tags) => edit({ cross_tags })} /> : (
          <>
            <h2 className="mb-2 font-semibold text-heading">{t("b2.tags.title")}</h2>
            <p className="text-sm">{view.cross_tags.map((c) => (locale === "en" ? c.name_en : c.name_ar)).join(t("common.listJoin")) || t("b2.tags.none")}</p>
          </>
        )}
      </Card>

      {sectionCodes.map((sd) => (
        <SectionEditor key={sd.code} def={sd} s={section(sd.code)} langs={langs} editable={editable} locale={locale === "en" ? "en" : "ar"}
          onChange={(p) => setSection(sd.code, p)} />
      ))}

      <div className="flex flex-wrap items-center gap-3">
        {editable ? (
          <>
            <Btn onClick={() => act(() => studioApi.save(lessonId, draft), t("b2.saved"))} disabled={!dirty}>{t("b2.studio.save")}</Btn>
            <Btn tone="outline" disabled={dirty || (view.publish_problems?.length ?? 0) > 0}
              onClick={() => act(() => studioApi.publish(lessonId), t("b2.studio.published"))}>{t("b2.studio.publish")}</Btn>
            {dirty && <span className="text-sm text-muted-foreground">{t("b2.studio.unsaved")}</span>}
          </>
        ) : (
          view.version === view.latest_version && (
            <Btn onClick={() => act(() => studioApi.newVersion(lessonId), t("b2.studio.newVersionMade"))}>{t("b2.studio.newVersion")}</Btn>
          )
        )}
        <Btn tone="outline" onClick={async () => { try { const c = await studioApi.copy(lessonId); window.location.assign(`/app/school/lessons/${org}/${c.lesson_id}`); } catch (e) { fail(e); } }}>{t("b2.studio.copy")}</Btn>
        <Btn tone="danger" onClick={async () => { try { await studioApi.archive(lessonId); window.location.assign(`/app/school/lessons/${org}`); } catch (e) { fail(e); } }}>{t("b2.studio.archive")}</Btn>
      </div>
      {editable && (view.publish_problems?.length ?? 0) > 0 && (
        <Card>
          <p className="font-medium">{t("b2.studio.problemsTitle")}</p>
          <ul className="mt-1 list-disc ps-6 text-sm" dir="ltr">{view.publish_problems?.map((p) => <li key={p}>{p}</li>)}</ul>
        </Card>
      )}
      {versions.length > 1 && (
        <section aria-labelledby="versions">
          <h2 id="versions" className="mb-2 font-semibold text-heading">{t("b2.studio.versions")}</h2>
          <ul className="flex flex-wrap gap-2">
            {versions.map((v) => (
              <li key={v.version}>
                <Btn tone={v.version === view.version ? "primary" : "outline"} onClick={() => load(v.version)}>
                  {t("b2.studio.versionStatus", { v: v.version, status: t(`b2.studio.status.${v.status}`) })}
                </Btn>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function BiText({ label, value, langs, editable, rows = 3, onChange }: {
  label: string; value: Bi | null | undefined; langs: ("ar" | "en")[]; editable: boolean; rows?: number; onChange: (v: Bi | null) => void;
}) {
  const t = useT();
  return (
    <div className="flex flex-col gap-2">
      {langs.map((lg) => (
        <label key={lg} className="flex flex-col gap-1.5">
          <span className="text-sm font-medium text-heading">{langs.length > 1 ? `${label} (${t(lg === "ar" ? "b9.copilot.arabic" : "b9.copilot.english")})` : label}</span>
          <textarea dir={lg === "ar" ? "rtl" : "ltr"} lang={lg} rows={rows} disabled={!editable} value={value?.[lg] ?? ""}
            onChange={(e) => { const next = { ...(value ?? {}), [lg]: e.target.value }; onChange(Object.values(next).some((x) => x) ? next : null); }}
            className="rounded-sm border border-border bg-background p-3" />
        </label>
      ))}
    </div>
  );
}

function SectionEditor({ def, s, langs, editable, locale, onChange }: {
  def: LessonTemplate["sections"][number]; s: StudioSection; langs: ("ar" | "en")[]; editable: boolean; locale: "ar" | "en";
  onChange: (p: Partial<StudioSection>) => void;
}) {
  const t = useT();
  const checks = s.checks ?? [];
  const sims = s.simulations ?? [];
  const [simSource, setSimSource] = useState<StudioSimulation["source"]>("phet");
  const [simRef, setSimRef] = useState("");
  return (
    <section aria-labelledby={`sec-${def.code}`}>
      <Card>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id={`sec-${def.code}`} className="text-xl font-semibold text-heading">{def.title[locale]}{def.core && <span className="ms-2 text-xs text-muted-foreground">{t("b2.studio.core")}</span>}</h2>
          <label className="flex items-center gap-2 text-sm">
            {t("b2.studio.minutes")}
            <input type="number" min={0} max={240} disabled={!editable} value={s.minutes ?? ""} placeholder={def.suggested_minutes ? String(def.suggested_minutes) : ""}
              onChange={(e) => onChange({ minutes: e.target.value ? Number(e.target.value) : null })}
              className="min-h-11 w-20 rounded-sm border border-border bg-background px-2" />
          </label>
        </div>
        <details className="mt-1 text-sm text-muted-foreground"><summary className="cursor-pointer">{t("b2.studio.guide")}</summary><p className="mt-1">{def.guide[locale]}</p></details>
        <div className="mt-3 grid gap-4 lg:grid-cols-2">
          <BiText label={t("b2.studio.teacherNotes")} value={s.teacher_notes} langs={langs} editable={editable} rows={5} onChange={(v) => onChange({ teacher_notes: v })} />
          <BiText label={t("b2.studio.pupilText")} value={s.pupil_text} langs={langs} editable={editable} rows={5} onChange={(v) => onChange({ pupil_text: v })} />
        </div>
        {def.checks && (
          <div className="mt-4 flex flex-col gap-3">
            <h3 className="font-medium text-heading">{t("b2.studio.checks")}</h3>
            {checks.map((c, i) => (
              <div key={i} className="flex flex-col gap-2 border-s-2 border-border ps-3">
                <BiText label={t("b2.studio.checkN", { n: i + 1 })} value={c} langs={langs} editable={editable} rows={2}
                  onChange={(v) => onChange({ checks: checks.map((x, j) => (j === i ? v ?? {} : x)) })} />
                {editable && <Btn tone="quiet" className="w-fit px-2 underline" onClick={() => onChange({ checks: checks.filter((_, j) => j !== i) })}>{t("b2.studio.remove")}</Btn>}
              </div>
            ))}
            {editable && checks.length < 10 && <Btn tone="outline" className="w-fit" onClick={() => onChange({ checks: [...checks, {}] })}>{t("b2.studio.addCheck")}</Btn>}
          </div>
        )}
        <div className="mt-4 flex flex-col gap-2">
          <h3 className="font-medium text-heading">{t("b2.studio.simulations")}</h3>
          {sims.length === 0 && <p className="text-sm text-muted-foreground">{t("b2.studio.noSimulations")}</p>}
          <ul className="text-sm">
            {sims.map((m, i) => (
              <li key={`${m.source}-${m.ref}`} className="flex flex-wrap items-center gap-2">
                <span>{t(`b2.studio.source.${m.source}`)}: <span dir="ltr" className="font-mono">{m.ref}</span></span>
                {editable && <Btn tone="quiet" className="px-2 underline" onClick={() => onChange({ simulations: sims.filter((_, j) => j !== i) })}>{t("b2.studio.remove")}</Btn>}
              </li>
            ))}
          </ul>
          {editable && sims.length < 3 && (
            <div className="flex flex-wrap items-end gap-3">
              <label className="flex flex-col gap-1.5">
                <span className="text-sm font-medium text-heading">{t("b2.studio.simSource")}</span>
                <select value={simSource} onChange={(e) => setSimSource(e.target.value as StudioSimulation["source"])} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
                  <option value="phet">{t("b2.studio.source.phet")}</option>
                  <option value="geogebra">{t("b2.studio.source.geogebra")}</option>
                </select>
              </label>
              <Field label={t("b2.studio.simRef")} hint={t(`b2.studio.simRefHint.${simSource}`)} value={simRef} dir="ltr" onChange={(e) => setSimRef(e.target.value.trim())} />
              <Btn tone="outline" disabled={simRef.length < 2} onClick={() => { onChange({ simulations: [...sims, { source: simSource, ref: simRef }] }); setSimRef(""); }}>{t("b2.studio.addSimulation")}</Btn>
            </div>
          )}
        </div>
      </Card>
    </section>
  );
}
