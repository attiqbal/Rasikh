"use client";

// A class's assignments (Rasikh B3), for its teachers and the school's leaders: set classwork or
// homework tagged to standards, review hand-ins, give feedback with one to three next steps and
// release it, and this week's retrieval quiz. The gradebook and groups are on the Grades tab.

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Btn, Surface } from "@/components/ui/primitives";
import { StandardName, when } from "@/components/rasikh";
import { SubjectPicker, useFormSubject } from "@/components/subject-picker";
import { ApiError, newKey } from "@/lib/api";
import {
  b3Api, isoFrom,
  type Assignment, type InputKind, type PickStandard, type Rubric, type Submissions, type Week,
} from "@/lib/assignments";
import { INK_CONTENT_TYPE, serialiseInk, type InkDocument } from "@/lib/ink";
import { camel, type Labels } from "@/lib/rasikh";
import { schoolsApi, type ClassDetail } from "@/lib/schools";
import { Select } from "@/components/ui/page";
import { HandedIn, LevelPicker, MarkOnPage, TeacherMedia } from "@/components/handed-in";
import { latest } from "@/components/rubrics";
import { Recorder } from "@/components/families/threads";
import { useRun, type Names } from "@/components/b3-grades";
import { TaskTutorSettings } from "@/components/ai-pupil";




export default function ClassAssignments({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [labels, setLabels] = useState<Labels>({});
  const [picker, setPicker] = useState<PickStandard[]>([]);
  const [list, setList] = useState<Assignment[] | null>(null);
  useTabTitle(klass ? t("b3.title", { name: klass.name }) : null);
  const addLabels = useCallback((more: Labels) => setLabels((l) => ({ ...l, ...more })), []);

  const load = useCallback(async () => {
    try {
      const items = await b3Api.forClass(id);
      setList(items);
      const ids = items.flatMap((a) => a.standard_ids);
      if (ids.length) {
        const more = await b3Api.labels(ids);
        setLabels((l) => ({ ...l, ...more }));
      }
    } catch { setError(t("b3.loadFailed")); }
  }, [id, t]);

  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("b3.notFound") : t("b3.loadFailed")));
    b3Api.standards(id).then((s) => {
      setPicker(s);
      setLabels((l) => ({ ...l, ...Object.fromEntries(s.map((x) => [x.id, x])) }));
    }, () => setPicker([]));
    void load();
  }, [id, t, load]);

  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const names: Names = new Map(klass.pupils.map((p) => [p.id, p.display_name]));
  return (
    <div className="flex flex-col gap-8">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("b3.backToClass")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b3.title", { name: klass.name })}</h1>
      <ErrorNote message={error} />
      <SetWork classId={id} orgId={klass.organisation_id} picker={picker} onMade={load} />
      <WorkList list={list} labels={labels} names={names} onChange={load} />
      <Retrieval classId={id} labels={labels} addLabels={addLabels} />
    </div>
  );
}

// ---- set work ----------------------------------------------------------------------------------

function SetWork({ classId, orgId, picker, onMade }: { classId: string; orgId: string; picker: PickStandard[]; onMade: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const { error, done, run } = useRun();
  const [kind, setKind] = useState<"classwork" | "homework">("homework");
  const [chosen, setChosen] = useState<string[]>([]);
  const [inputs, setInputs] = useState<InputKind[]>(["text", "ink"]);
  const [required, setRequired] = useState<InputKind | "">("");
  const [pisa, setPisa] = useState(false);
  const [rubrics, setRubrics] = useState<Rubric[]>([]);
  const [rubric, setRubric] = useState("");
  useEffect(() => { b3Api.rubrics(orgId).then((r) => setRubrics(latest(r)), () => setRubrics([])); }, [orgId]);
  const [key, setKey] = useState(() => newKey("assignment"));
  const [own, setSubject] = useFormSubject();
  const subjects = [...new Set(picker.map((s) => s.subject))];
  const subject = subjects.includes(own) ? own : subjects[0];

  function toggle<T>(list: T[], v: T): T[] { return list.includes(v) ? list.filter((x) => x !== v) : [...list, v]; }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const points = Number(f.get("max_points") || 0);
    const ok = await run(() => b3Api.create(classId, {
      kind, title: String(f.get("title")), instructions: String(f.get("instructions")), standard_ids: chosen,
      opens_at: isoFrom(String(f.get("opens_at"))), due_at: isoFrom(String(f.get("due_at"))),
      estimated_minutes: Number(f.get("minutes")), max_points: !rubric && points > 0 ? points : undefined, rubric_id: rubric || undefined,
      response_types: inputs, required_input: required || null, task_tags: pisa ? ["pisa_style"] : [],
    }, key), t("b3.set.saved"));
    if (ok) { setKey(newKey("assignment")); setChosen([]); await onMade(); }
  }

  return (
    <section aria-labelledby="set-work" className="flex flex-col gap-3">
      <h2 id="set-work" className="text-2xl font-semibold text-heading">{t("b3.set.title")}</h2>
      <Surface className="p-5">
        <form onSubmit={submit} className="flex flex-col gap-4">
          <fieldset className="flex flex-wrap gap-4">
            <legend className="mb-1 text-sm font-medium text-heading">{t("b3.set.kind")}</legend>
            {(["homework", "classwork"] as const).map((k) => (
              <label key={k} className="inline-flex min-h-11 items-center gap-2">
                <input type="radio" name="kind" checked={kind === k} onChange={() => setKind(k)} />
                {t(`b3.kind.${k}`)}
              </label>
            ))}
          </fieldset>
          <Field label={t("b3.set.name")} name="title" required maxLength={200} />
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("b3.set.instructions")}</span>
            <textarea name="instructions" required rows={4} className="w-full rounded-md border border-border bg-background p-3 text-base text-heading" />
          </label>
          <fieldset>
            <legend className="mb-1 text-sm font-medium text-heading">{t("b3.set.standards")}</legend>
            <p className="mb-2 text-sm text-muted-foreground">{t("b3.set.standardsHint")}</p>
            {picker.length === 0 ? <p className="text-muted-foreground">{t("b3.set.noStandards")}</p> : (<>
              <div className="mb-2"><SubjectPicker value={subject} only={subjects} onChange={(s) => { setSubject(s); setChosen([]); }} /></div>
              <ul className="flex max-h-64 flex-col gap-1 overflow-y-auto rounded-md border border-border px-3 py-1" tabIndex={0} aria-label={t("b3.set.standards")}>
                {picker.filter((s) => s.subject === subject).map((s) => {
                  const off = chosen.length >= 5 && !chosen.includes(s.id);
                  return (
                    <li key={s.id}>
                      <label className={`inline-flex min-h-11 items-start gap-2 ${off ? "opacity-50" : ""}`}>
                        <input type="checkbox" className="mt-1" disabled={off} checked={chosen.includes(s.id)} onChange={() => setChosen((c) => toggle(c, s.id))} />
                        <span>
                          <span dir="ltr" className="font-mono text-sm text-muted-foreground">{s.code}</span>{" "}
                          {locale === "en" && s.text_en ? s.text_en : s.text_ar}
                        </span>
                      </label>
                    </li>
                  );
                })}
              </ul>
            </>)}
          </fieldset>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={t("b3.set.opens")} name="opens_at" type="datetime-local" required />
            <Field label={t("b3.set.due")} name="due_at" type="datetime-local" required />
            <Field label={t("b3.set.minutes")} name="minutes" type="number" min={1} max={240} defaultValue={20} required />
            {!rubric && <Field label={t("b3.set.points")} hint={t("b3.set.pointsHint")} name="max_points" type="number" min={1} max={1000} />}
            <Select label={t("rubric.use")} hint={t("rubric.useHint")} value={rubric} onChange={(e) => setRubric(e.target.value)}>
              <option value="">{t("rubric.none")}</option>
              {rubrics.map((r) => <option key={r.id} value={r.id}>{r.title} ({t("rubric.points", { n: r.max_points })})</option>)}
            </Select>
          </div>
          <Link href={`/app/school/rubrics/${orgId}`} className="inline-flex min-h-11 w-fit items-center underline">{t("rubric.title")}</Link>
          <fieldset className="flex flex-wrap gap-4">
            <legend className="mb-1 text-sm font-medium text-heading">{t("b3.set.inputs")}</legend>
            {(["text", "ink", "file"] as const).map((k) => (
              <label key={k} className="inline-flex min-h-11 items-center gap-2">
                <input type="checkbox" checked={inputs.includes(k)} onChange={() => setInputs((c) => toggle(c, k))} />
                {t(`b3.input.${k}`)}
              </label>
            ))}
          </fieldset>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("b3.set.required")}</span>
            <select value={required} onChange={(e) => setRequired(e.target.value as InputKind | "")} className="min-h-12 w-full rounded-sm border border-border bg-background px-3">
              <option value="">{t("b3.set.pupilChooses")}</option>
              {inputs.map((k) => <option key={k} value={k}>{t(`b3.input.${k}`)}</option>)}
            </select>
          </label>
          <label className="inline-flex min-h-11 items-center gap-2">
            <input type="checkbox" checked={pisa} onChange={() => setPisa(!pisa)} />
            {t("b3.set.pisa")}
          </label>
          <ErrorNote message={error} />
          {done && <p role="status" className="text-sm">{done}</p>}
          <Btn type="submit" className="w-fit" disabled={chosen.length === 0}>{t("b3.set.save")}</Btn>
        </form>
      </Surface>
    </section>
  );
}

// ---- the class's work ---------------------------------------------------------------------------

function WorkList({ list, labels, names, onChange }: { list: Assignment[] | null; labels: Labels; names: Names; onChange: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const { error, done, run } = useRun();
  const [open, setOpen] = useState<string | null>(null);

  async function publish(a: Assignment) {
    let note = t("b3.work.published");
    const ok = await run(async () => {
      const out = await b3Api.publish(a.id);
      const over = Object.keys(out.over_homework_limit).length;
      if (over > 0) note = t("b3.work.overLimit", { n: over });
    });
    if (ok) { await onChange(); await run(async () => undefined, note); }
  }

  return (
    <section aria-labelledby="work" className="flex flex-col gap-3">
      <h2 id="work" className="text-2xl font-semibold text-heading">{t("b3.work.title")}</h2>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}
      <Surface className="p-5">
        {!list ? <p className="text-muted-foreground">{t("common.loading")}</p> : list.length === 0 ? (
          <p className="text-muted-foreground">{t("b3.work.none")}</p>
        ) : (
          <ul className="flex flex-col gap-4">
            {list.map((a) => (
              <li key={a.id} className="flex flex-col gap-2 border-b border-border pb-4 last:border-0">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span>
                    <span className="font-semibold text-heading">{a.title}</span>{" "}
                    <span className="text-sm text-muted-foreground">
                      {t(`b3.kind.${a.kind}`)} · {t(`b3.status.${a.status}`)} · {t("b3.work.due", { when: when(a.due_at, locale) })}
                    </span>
                  </span>
                  <span className="flex flex-wrap gap-2">
                    {a.status === "draft" && <>
                      <Btn tone="primary" onClick={() => publish(a)}>{t("b3.work.publish")}</Btn>
                      <Btn tone="danger" onClick={() => run(() => b3Api.remove(a.id)).then((ok) => { if (ok) void onChange(); })}>{t("b3.work.delete")}</Btn>
                    </>}
                    {a.status === "published" && (
                      <Btn tone="outline" onClick={() => run(() => b3Api.close(a.id), t("b3.work.closed")).then((ok) => { if (ok) void onChange(); })}>{t("b3.work.close")}</Btn>
                    )}
                    {a.status !== "draft" && (
                      <Btn tone="outline" aria-expanded={open === a.id} onClick={() => setOpen(open === a.id ? null : a.id)}>{t("b3.work.handIns")}</Btn>
                    )}
                  </span>
                </div>
                <ul className="flex flex-col gap-1 text-sm">
                  {a.standard_ids.map((s) => <li key={s}><StandardName labels={labels} id={s} /></li>)}
                </ul>
                {open === a.id && <HandIns assignmentId={a.id} names={names} />}
                {!a.supervised && (
                  <details>
                    <summary className="target cursor-pointer text-sm underline">{t("b9p.tutorTitle")}</summary>
                    <TaskTutorSettings taskId={a.id} />
                  </details>
                )}
              </li>
            ))}
          </ul>
        )}
      </Surface>
    </section>
  );
}

function HandIns({ assignmentId, names }: { assignmentId: string; names: Names }) {
  const t = useT();
  const { error, done, run } = useRun();
  const [data, setData] = useState<Submissions | null>(null);
  const load = useCallback(() => b3Api.submissions(assignmentId).then(setData, () => setData(null)), [assignmentId]);
  useEffect(() => { void load(); }, [load]);
  if (!data) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const handedIn = data.pupils.filter((p) => p.submission?.status === "submitted" || p.submission?.status === "returned").length;

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">{t("b3.handIns.count", { n: handedIn, of: data.pupils.length })}</p>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}
      <ul className="flex flex-col gap-3">
        {data.pupils.map((p) => (
          <li key={p.pupil_id} className="rounded-md border border-border p-3">
            <p className="font-semibold text-heading">{names.get(p.pupil_id) ?? t("b3.unknownPupil")}</p>
            {!p.submission || p.submission.status === "draft" ? (
              <p className="text-sm text-muted-foreground">{t("b3.handIns.notYet")}</p>
            ) : (
              <>
                {p.submission.late && <p className="text-sm text-muted-foreground">{t("b3.handIns.late")}</p>}
                {p.submission.text && <p className="my-2 whitespace-pre-wrap">{p.submission.text}</p>}
                {(p.submission.file_ids.length > 0 || p.submission.ink_ids.length > 0) && (
                  <HandedIn assignmentId={assignmentId} pupil={p.pupil_id} name={names.get(p.pupil_id) ?? ""} submission={p.submission} />
                )}
                <FeedbackForm assignment={data.assignment} pupilId={p.pupil_id} current={p.feedback} inkId={p.submission.ink_ids.at(-1)}
                  onSaved={async (released) => { await load(); await run(async () => undefined, released ? t("b3.feedback.released") : t("b3.feedback.saved")); }}
                  onError={(m) => run(() => Promise.reject(new ApiError(422, m)))} />
              </>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function FeedbackForm({ assignment, pupilId, current, inkId, onSaved, onError }: {
  assignment: Submissions["assignment"]; pupilId: string; inkId?: string; current: Submissions["pupils"][number]["feedback"];
  onSaved: (released: boolean) => Promise<void>; onError: (message: string) => void;
}) {
  const t = useT();
  const released = Boolean(current?.released_at);
  const [steps, setSteps] = useState<string[]>(current?.next_steps.map((s) => s.text) ?? [""]);
  const [levels, setLevels] = useState<Record<string, number>>(current?.levels ?? {});
  const [voice, setVoice] = useState<Blob | null>(null);
  const [marked, setMarked] = useState<InkDocument | null>(null);
  const criteria = assignment.criteria ?? [];
  const ready = steps.some((s) => s.trim()) && criteria.every((c) => levels[c.code] !== undefined);

  async function save(e: FormEvent<HTMLFormElement>, release: boolean) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const points = f.get("points");
    try {
      // The voice note and pen marks go on a draft: feedback cannot change once it is released.
      const extras = voice !== null || marked !== null;
      const saved = await b3Api.feedback(assignment.id, pupilId, {
        next_steps: steps.filter((s) => s.trim()).map((text) => ({ text })),
        comment: String(f.get("comment") || "") || undefined,
        points: points === null || points === "" ? undefined : Number(points),
        levels: criteria.length ? levels : undefined,
        release: release && !extras,
      });
      if (voice) await b3Api.sendVoice(saved.id, voice);
      if (marked) await b3Api.sendInk(saved.id, serialiseInk(marked), INK_CONTENT_TYPE);
      if (release && extras) await b3Api.release(saved.id);
      await onSaved(release);
    } catch (err) { onError(err instanceof ApiError ? String(err.message) : t("b3.saveFailed")); }
  }

  if (released && current) {
    return (
      <div className="mt-2 text-sm">
        <p className="font-medium text-heading">{t("b3.feedback.releasedOn")}</p>
        {current.comment && <p className="whitespace-pre-wrap">{current.comment}</p>}
        <TeacherMedia feedback={current} />
        <ol className="ms-5 list-decimal">
          {current.next_steps.map((s) => (
            <li key={s.step}>{s.text}{s.response ? <span className="block text-muted-foreground">{t("b3.feedback.answer", { text: s.response })}</span> : null}</li>
          ))}
        </ol>
      </div>
    );
  }
  return (
    <form onSubmit={(e) => save(e, (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "release")} className="mt-2 flex flex-col gap-3">
      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium text-heading">{t("b3.feedback.steps")}</legend>
        {steps.map((s, i) => (
          <input key={i} aria-label={t("b3.feedback.step", { n: i + 1 })} value={s} maxLength={300}
            onChange={(e) => setSteps(steps.map((x, j) => (j === i ? e.target.value : x)))}
            className="min-h-12 w-full rounded-sm border border-border bg-background px-3" />
        ))}
        {steps.length < 3 && <button type="button" className="min-h-11 w-fit underline" onClick={() => setSteps([...steps, ""])}>{t("b3.feedback.addStep")}</button>}
      </fieldset>
      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("b3.feedback.comment")}</span>
        <textarea name="comment" rows={2} defaultValue={current?.comment ?? ""} className="w-full rounded-md border border-border bg-background p-3" />
      </label>
      {assignment.max_points && !assignment.rubric_id && (
        <Field label={t("b3.feedback.points", { max: assignment.max_points })} name="points" type="number" min={0} max={assignment.max_points} defaultValue={current?.points ?? undefined} />
      )}
      {criteria.length > 0 && <LevelPicker criteria={criteria} value={levels} onChange={setLevels} />}
      <Recorder voice={voice} setVoice={setVoice} />
      {inkId && <MarkOnPage assignmentId={assignment.id} pupil={pupilId} file={inkId} value={marked} onChange={setMarked} />}
      {current && !voice && !marked && <TeacherMedia feedback={current} />}
      <span className="flex flex-wrap gap-2">
        <Btn type="submit" tone="outline" value="save" disabled={!ready}>{t("b3.feedback.save")}</Btn>
        <Btn type="submit" value="release" disabled={!ready}>{t("b3.feedback.release")}</Btn>
      </span>
    </form>
  );
}

// ---- weekly retrieval ---------------------------------------------------------------------------

function Retrieval({ classId, labels, addLabels }: { classId: string; labels: Labels; addLabels: (l: Labels) => void }) {
  const t = useT();
  const locale = useLocale();
  const { error, done, run } = useRun();
  const [week, setWeek] = useState<Week | null>(null);
  const load = useCallback(async () => {
    const w = await b3Api.week(classId);
    setWeek(w);
    const ids = w.sets.flatMap((s) => s.standard_ids);
    if (ids.length) addLabels(await b3Api.labels(ids));
  }, [classId, addLabels]);
  useEffect(() => { load().catch(() => setWeek(null)); }, [load]);

  return (
    <section aria-labelledby="retrieval" className="flex flex-col gap-3">
      <h2 id="retrieval" className="text-2xl font-semibold text-heading">{t("b3.retrieval.title")}</h2>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}
      <Surface className="p-5">
        {!week ? <p className="text-muted-foreground">{t("common.loading")}</p> : !week.enabled ? (
          <p className="text-muted-foreground">{t("b3.retrieval.off")}</p>
        ) : week.sets.length === 0 ? (
          <p className="text-muted-foreground">{t("b3.retrieval.nothing")}</p>
        ) : (
          <ul className="flex flex-col gap-4">
            {week.sets.map((s) => (
              <li key={s.id} className="flex flex-col gap-2">
                <p className="text-sm text-muted-foreground">{t("b3.retrieval.week", { when: when(s.week_start, locale) })} · {t(`b3.retrieval.status.${s.status}`)}</p>
                <ul className="flex flex-col gap-1">
                  {s.standard_ids.map((sid) => (
                    <li key={sid} className="text-sm">
                      <StandardName labels={labels} id={sid} />{" "}
                      <span className="text-muted-foreground">{t("b3.retrieval.weeksAgo", { n: s.reasons[sid]?.weeks_ago ?? 0 })}</span>
                    </li>
                  ))}
                </ul>
                {s.status === "proposed" && (
                  <span className="flex flex-wrap gap-2">
                    <Btn onClick={() => run(() => b3Api.publishSet(s.id), t("b3.retrieval.published")).then((ok) => { if (ok) void load(); })}>{t("b3.retrieval.publish")}</Btn>
                    <Btn tone="outline" onClick={() => run(() => b3Api.skipSet(s.id)).then((ok) => { if (ok) void load(); })}>{t("b3.retrieval.skip")}</Btn>
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </Surface>
    </section>
  );
}
