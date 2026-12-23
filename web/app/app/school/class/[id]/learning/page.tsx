"use client";

// A class's learning (Rasikh WS4, WS5 and WS9), for its teachers and the school's leaders:
// set checks and practice, see the class picture after a check, this week's study profile
// (growth beside pupils who started in the same band, focus with reasons, suggestions), support
// plans, and the class report for each period. Pupils are listed by name, never ranked.
// Profile figures are study aids; only period reports from supervised checks are evidence.

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, Field, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, StandardName, StudyAidNotes, day, when } from "@/components/rasikh";
import { ThinkingSection } from "@/components/thinking-teacher";
import { AiSection } from "@/components/ai-teacher";
import { FiguresRow, ReportHeader, StandardTitle, type Figures } from "@/components/report-bits";
import { ApiError } from "@/lib/api";
import {
  loopApi, profileApi, reportsApi,
  type ClassProfile, type Json, type Picture, type Plan, type Snapshot, type Window, camel } from "@/lib/rasikh";
import { schoolsApi, type ClassDetail } from "@/lib/schools";
import { StandardChooser, useSay } from "@/components/questions/bits";
import { SubjectPicker, useSubject, useSubjectName } from "@/components/subject-picker";
import { questionsApi } from "@/lib/questions";

export default function ClassLearning({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [subject, setSubject] = useSubject();
  const [error, setError] = useState<string | null>(null);
  useTabTitle(klass ? t("rasikh.teacher.title", { name: klass.name }) : null);
  useEffect(() => {
    schoolsApi.klass(id).then(setKlass, (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
  }, [id, t]);
  if (!klass) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const names = new Map(klass.pupils.map((p) => [p.id, p.display_name]));
  return (
    <div className="flex flex-col gap-8">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("rasikh.teacher.backToClass")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("rasikh.teacher.title", { name: klass.name })}</h1>
      <Checks classId={id} names={names} />
      <SubjectPicker value={subject} onChange={setSubject} />
      <PracticeForm key={`practice-${subject}`} classId={id} orgId={klass.organisation_id} subject={subject} />
      <ProfileSection key={`profile-${subject}`} classId={id} subject={subject} />
      <ClassReports key={`reports-${subject}`} classId={id} orgId={klass.organisation_id} subject={subject} />
      <Plans classId={id} names={names} subject={subject} />
      <ThinkingSection classId={id} names={names} />
      <AiSection classId={id} />
    </div>
  );
}

// ---- checks and practice ---------------------------------------------------------------------

function Checks({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [windows, setWindows] = useState<Window[] | null>(null);
  const [picture, setPicture] = useState<Picture | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  useEffect(() => { loopApi.windows(classId).then(setWindows, () => setError(t("rasikh.loadFailed"))); }, [classId, t]);

  async function run(action: () => Promise<unknown>, ok: string) {
    setError(null);
    setDone(null);
    try { await action(); setDone(ok); } catch (e) { setError(e instanceof ApiError ? (e.code === "no_questions" ? t("questions.err.noQuestions") : e.message) : t("rasikh.saveFailed")); }
  }

  async function practise(standard: string) {
    const opens = new Date();
    const closes = new Date(opens.getTime() + 7 * 86_400_000);
    await run(() => loopApi.assignPractice(classId, [standard], opens.toISOString(), closes.toISOString()), t("rasikh.teacher.practiceSet"));
  }

  return (
    <section aria-labelledby="checks" className="flex flex-col gap-3">
      <h2 id="checks" className="text-2xl font-semibold text-heading">{t("rasikh.teacher.checks")}</h2>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}
      <Card>
        {!windows ? <p className="text-muted-foreground">{t("common.loading")}</p> : windows.length === 0 ? (
          <p className="text-muted-foreground">{t("rasikh.teacher.noWindows")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {windows.map((w) => (
              <li key={w.id} className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  <span className="font-semibold text-heading">{subjectName(w.subject)}: {t(`rasikh.kind.${camel(w.kind)}`)}</span>{" "}
                  <span className="text-sm text-muted-foreground">
                    {t("rasikh.teacher.windowDates", { from: when(w.opens_at, locale), to: when(w.closes_at, locale) })}
                    {w.supervised ? ` · ${t("rasikh.teacher.supervised")}` : ""}
                  </span>
                </span>
                <span className="flex flex-wrap gap-2">
                  <Button variant="accent" onClick={() => run(() => loopApi.assignCheck(classId, w.id), t("rasikh.teacher.checkSet"))}>{t("rasikh.teacher.setForClass")}</Button>
                  <Button variant="ghost" onClick={() => loopApi.picture(classId, w.id).then(setPicture, (e) => setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed")))}>
                    {t("rasikh.teacher.seePicture")}
                  </Button>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
      {picture && (
        <Card>
          <h3 className="mb-2 font-semibold text-heading">{t("rasikh.teacher.pictureTitle", { sat: picture.sat, roster: picture.roster })}</h3>
          {picture.placeholder_note && <Note tone="warn">{t("rasikh.placeholderNote")}</Note>}
          {!picture.reportable && <p className="my-2 text-sm text-muted-foreground">{t("rasikh.teacher.notReportable")}</p>}
          <ul className="flex flex-col gap-3">
            {Object.entries(picture.bands_by_standard).map(([sid, bands]) => {
              const group = picture.groups.find((g) => g.standard_id === sid);
              return (
                <li key={sid} className="flex flex-col gap-1">
                  <StandardName labels={picture.labels} id={sid} />
                  <span className="text-sm text-muted-foreground">
                    {Object.entries(bands).map(([b, n]) => t("rasikh.teacher.bandCount", { band: b, n })).join(" · ")}
                  </span>
                  {group && group.pupils.length > 0 && (
                    <span className="flex flex-wrap items-center gap-2 text-sm">
                      {t("rasikh.teacher.groupNeeds", { names: group.pupils.map((p) => names.get(p) ?? "?").join(", ") })}
                      <button type="button" className="min-h-11 underline" onClick={() => practise(sid)}>{t("rasikh.teacher.setPractice")}</button>
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
          {picture.needs_recheck.length > 0 && (
            <p className="mt-3 text-sm">{t("rasikh.teacher.needsRecheck", { names: picture.needs_recheck.map((p) => names.get(p) ?? "?").join(", ") })}</p>
          )}
        </Card>
      )}
    </section>
  );
}

/** Practice on standards the teacher picks. Standards with no question yet cannot be ticked. */
function PracticeForm({ classId, orgId, subject }: { classId: string; orgId: string; subject: string }) {
  const t = useT();
  const say = useSay();
  const [chosen, setChosen] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  async function go() {
    setError(null); setDone(false);
    const opens = new Date();
    try {
      await loopApi.assignPractice(classId, chosen, opens.toISOString(), new Date(opens.getTime() + 7 * 86_400_000).toISOString());
      setChosen([]); setDone(true);
    } catch (e) { setError(say(e)); }
  }
  return (
    <section aria-labelledby="practice" className="flex flex-col gap-3">
      <h2 id="practice" className="text-2xl font-semibold text-heading">{t("questions.setPractice")}</h2>
      <Card>
        <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void go(); }}>
          <p className="text-muted-foreground">{t("questions.setPracticeHow")}</p>
          <StandardChooser load={async () => questionsApi.forClass(classId, subject)} deps={[classId, subject]} chosen={chosen} onChange={(ids) => { setChosen(ids); setDone(false); }} max={5} use="practice" need={1} empty={t("questions.nonePractice")} />
          <Link href={`/app/questions/school/${orgId}`} className="inline-flex min-h-11 w-fit items-center underline">{t("questions.goWrite")}</Link>
          <ErrorNote message={error} />
          {done && <p role="status">{t("rasikh.teacher.practiceSet")}</p>}
          <Button type="submit" className="w-fit" disabled={chosen.length === 0}>{t("questions.setPracticeGo")}</Button>
        </form>
      </Card>
    </section>
  );
}

// ---- learner profile -------------------------------------------------------------------------

function ProfileSection({ classId, subject }: { classId: string; subject: string }) {
  const t = useT();
  const [view, setView] = useState<ClassProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try { setView(await profileApi.klass(classId, subject)); } catch { setError(t("rasikh.loadFailed")); }
  }, [classId, subject, t]);
  useEffect(() => { void load(); }, [load]);

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try { await action(); await load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  const pupils = view ? [...view.pupils].sort((a, b) => a.name.localeCompare(b.name)) : [];
  return (
    <section aria-labelledby="profile" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h2 id="profile" className="text-2xl font-semibold text-heading">{t("rasikh.teacher.thisWeek")}</h2>
        <Button variant="ghost" onClick={() => run(() => profileApi.refresh(classId, subject))}>{t("rasikh.teacher.refresh")}</Button>
      </div>
      <ErrorNote message={error} />
      {!view ? <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <Card>
            <div className="overflow-x-auto">
              <table className="w-full text-start text-sm">
                <thead>
                  <tr>
                    <th className="pe-4 text-start">{t("rasikh.teacher.pupil")}</th>
                    <th className="pe-4 text-start">{t("rasikh.teacher.bands")}</th>
                    <th className="pe-4 text-start">{t("rasikh.teacher.growth")}</th>
                    <th className="pe-4 text-start">{t("rasikh.teacher.focus")}</th>
                  </tr>
                </thead>
                <tbody>
                  {pupils.map((p) => (
                    <tr key={p.pupil_id} className="border-t border-border align-top">
                      <td className="py-2 pe-4">
                        {p.name}
                        {p.needs_conversation && <span className="block text-xs text-primary">{t("rasikh.teacher.needsConversation")}</span>}
                      </td>
                      <td className="py-2 pe-4">{p.band_now === null ? "–" : p.band_start !== null && p.band_start !== p.band_now ? t("rasikh.teacher.bandFromTo", { from: p.band_start, to: p.band_now }) : t("rasikh.band", { n: p.band_now })}</td>
                      <td className="py-2 pe-4">
                        {p.compared_with > 0 && p.growth !== null
                          ? t("rasikh.teacher.growthBeside", { n: p.compared_with, growth: p.growth, middle: p.similar_start_middle_growth ?? "–" })
                          : t("rasikh.teacher.tooFewToCompare")}
                        {p.percentile_now !== null && <span className="block text-xs text-muted-foreground">{t("rasikh.profile.percentile", { p: p.percentile_now })}</span>}
                      </td>
                      <td className="py-2 pe-4">
                        <ul>{p.focus.map((f) => <li key={f.standard_id}><StandardName labels={view.labels} id={f.standard_id} /> <span className="text-xs text-muted-foreground">({t(`rasikh.reason.${camel(f.reason)}`)})</span></li>)}</ul>
                        {p.focus_status === "awaiting_teacher" && (
                          <span className="flex gap-2">
                            <button type="button" className="min-h-11 underline" onClick={() => run(() => profileApi.decideFocus(classId, p.pupil_id, view.week_start, true, subject))}>{t("rasikh.teacher.approveFocus")}</button>
                            <button type="button" className="min-h-11 underline" onClick={() => run(() => profileApi.decideFocus(classId, p.pupil_id, view.week_start, false, subject))}>{t("rasikh.teacher.declineFocus")}</button>
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-muted-foreground">{t("rasikh.teacher.minGroup", { n: view.min_group })}</p>
          </Card>
          {view.suggestions.length > 0 && (
            <Card>
              <h3 className="mb-2 font-semibold text-heading">{t("rasikh.teacher.suggestions")}</h3>
              <ul className="flex flex-col gap-3">
                {view.suggestions.map((s) => (
                  <li key={s.id} className="flex flex-col gap-1">
                    <StandardName labels={view.labels} id={s.standard_id} />
                    {s.kind !== "class" && s.pupils.length > 0 && (
                      <span className="text-sm">{t("rasikh.teacher.groupNeeds", { names: s.pupils.map((id) => pupils.find((p) => p.pupil_id === id)?.name ?? "?").join(t("common.listJoin")) })}</span>
                    )}
                    <span className="text-sm">{t(`rasikh.outline.${camel(s.outline.replace("profile.outline.", ""))}`)}</span>
                    <span className="text-xs text-muted-foreground">{t(`rasikh.suggestionKind.${camel(s.kind)}`)} · {t(`rasikh.suggestionStatus.${camel(s.status)}`)}</span>
                    {s.status === "suggested" && (
                      <span className="flex gap-2">
                        <button type="button" className="min-h-11 underline" onClick={() => run(() => profileApi.decideSuggestion(s.id, "approved"))}>{t("rasikh.teacher.useIt")}</button>
                        <button type="button" className="min-h-11 underline" onClick={() => run(() => profileApi.decideSuggestion(s.id, "dismissed"))}>{t("rasikh.teacher.dismiss")}</button>
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </Card>
          )}
          {Object.keys(view.heatmap).length > 0 && (
            <Card>
              <h3 className="mb-2 font-semibold text-heading">{t("rasikh.teacher.heatmap")}</h3>
              <ul className="flex flex-col gap-2">
                {Object.entries(view.heatmap).map(([sid, bands]) => (
                  <li key={sid} className="flex flex-col">
                    <StandardName labels={view.labels} id={sid} />
                    <span className="text-sm text-muted-foreground">{Object.entries(bands).map(([b, n]) => t("rasikh.teacher.bandCount", { band: b, n })).join(" · ")}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
          <StudyAidNotes placeholder={view.placeholder_note} local={view.locally_configured} />
        </>
      )}
    </section>
  );
}

// ---- support plans ---------------------------------------------------------------------------

function Plans({ classId, names, subject }: { classId: string; names: Map<string, string>; subject: string }) {
  const t = useT();
  const subjectName = useSubjectName();
  const locale = useLocale();
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pupil, setPupil] = useState("");
  const [level, setLevel] = useState(1);
  const [actions, setActions] = useState("");
  const [review, setReview] = useState("");
  const load = useCallback(async () => {
    try { setPlans(await reportsApi.plans(classId)); } catch { setError(t("rasikh.loadFailed")); }
  }, [classId, t]);
  useEffect(() => { void load(); }, [load]);

  async function open(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await reportsApi.openPlan(classId, { pupil_id: pupil, subject, level, actions, review_on: review, standard_ids: [] });
      setActions("");
      await load();
    } catch (err) { setError(err instanceof ApiError ? err.message : t("rasikh.saveFailed")); }
  }

  async function close(plan: string) {
    setError(null);
    try { await reportsApi.closePlan(plan, "met"); await load(); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("rasikh.saveFailed")); }
  }

  return (
    <section aria-labelledby="plans" className="flex flex-col gap-3">
      <h2 id="plans" className="text-2xl font-semibold text-heading">{t("rasikh.plans.title")}</h2>
      <ErrorNote message={error} />
      <Card>
        {!plans ? <p className="text-muted-foreground">{t("common.loading")}</p> : plans.length === 0 ? (
          <p className="text-muted-foreground">{t("rasikh.plans.none")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {plans.map((p) => (
              <li key={p.plan_id} className="flex flex-col gap-1">
                <span className="font-semibold text-heading">{p.name || names.get(p.pupil_id) || "?"} · {subjectName(p.subject)} · {t("rasikh.plans.level", { n: p.level })}</span>
                <span className="text-sm">{p.actions}</span>
                <span className="text-xs text-muted-foreground">
                  {t("rasikh.plans.reviewOn", { date: day(p.review_on, locale) })}
                  {p.awaiting_parent_agreement ? ` · ${t("rasikh.plans.awaitingParent")}` : ""}
                </span>
                <button type="button" className="min-h-11 w-fit underline" onClick={() => close(p.plan_id)}>{t("rasikh.plans.closeMet")}</button>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card>
        <form onSubmit={open} className="flex flex-col gap-3">
          <h3 className="font-semibold text-heading">{t("rasikh.plans.openIn", { subject: subjectName(subject) })}</h3>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.teacher.pupil")}</span>
            <select required value={pupil} onChange={(e) => setPupil(e.target.value)} className="min-h-12 w-full rounded-sm border border-border bg-background px-3">
              <option value="">{t("rasikh.plans.choosePupil")}</option>
              {[...names.entries()].sort((a, b) => a[1].localeCompare(b[1])).map(([pid, n]) => <option key={pid} value={pid}>{n}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.plans.levelLabel")}</span>
            <select value={level} onChange={(e) => setLevel(Number(e.target.value))} className="min-h-12 w-full rounded-sm border border-border bg-background px-3">
              {[1, 2, 3].map((n) => <option key={n} value={n}>{t(`rasikh.plans.levelName${n}`)}</option>)}
            </select>
          </label>
          <Field label={t("rasikh.plans.actions")} required maxLength={500} value={actions} onChange={(e) => setActions(e.target.value)} />
          <Field label={t("rasikh.plans.reviewDate")} type="date" required value={review} onChange={(e) => setReview(e.target.value)} />
          <Button className="self-start">{t("rasikh.plans.openButton")}</Button>
        </form>
      </Card>
    </section>
  );
}

// ---- period reports for this class -----------------------------------------------------------

function ClassReports({ classId, orgId, subject }: { classId: string; orgId: string; subject: string }) {
  const t = useT();
  const [snaps, setSnaps] = useState<Snapshot[] | null>(null);
  const [report, setReport] = useState<Json | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { reportsApi.snapshots(orgId, subject).then(setSnaps, () => setSnaps([])); }, [orgId, subject]);
  const locale = useLocale();
  return (
    <section aria-labelledby="reports" className="flex flex-col gap-3">
      <h2 id="reports" className="text-2xl font-semibold text-heading">{t("rasikh.reports.classTitle")}</h2>
      <ErrorNote message={error} />
      <Card>
        {!snaps ? <p className="text-muted-foreground">{t("common.loading")}</p> : snaps.length === 0 ? (
          <p className="text-muted-foreground">{t("rasikh.reports.noneYet")}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {snaps.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center justify-between gap-2">
                <span>{locale === "ar" ? s.period.name_ar : s.period.name_en} {s.school_year}</span>
                <span className="flex flex-wrap gap-3 text-sm">
                  <button type="button" className="min-h-11 underline" onClick={() => reportsApi.classReport(classId, s.id).then(setReport, (e) => setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed")))}>{t("rasikh.reports.open")}</button>
                  <a className="inline-flex min-h-11 items-center underline" href={reportsApi.packUrl(classId, s.id, "html")}>{t("rasikh.reports.printPack")}</a>
                  <a className="inline-flex min-h-11 items-center underline" href={reportsApi.packUrl(classId, s.id, "csv")}>{t("rasikh.reports.csv")}</a>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
      {report && <ClassReport r={report} />}
    </section>
  );
}

function ClassReport({ r }: { r: Json }) {
  const t = useT();
  const whole = r.whole_class as Figures | null;
  const by = (r.by_standard as (Figures & { code: string; title_ar?: string; title_en?: string | null; standard_id: string })[]) ?? [];
  const below = (r.below_minimum as { pupil_id: string; name: string; standards: string[]; support_level: number | null }[]) ?? [];
  return (
    <Card>
      <ReportHeader h={r} />
      {whole && <div className="my-3"><FiguresRow f={whole} /></div>}
      <ul className="flex flex-col gap-2">
        {by.map((s) => <li key={s.standard_id} className="flex flex-col"><StandardTitle s={s} /><FiguresRow f={s} /></li>)}
      </ul>
      {below.length > 0 && (
        <div className="mt-4">
          <h3 className="font-semibold text-heading">{t("rasikh.reports.belowList")}</h3>
          <ul className="text-sm">
            {below.map((p) => (
              <li key={p.pupil_id}>{p.name}: <span dir="ltr" className="font-mono">{p.standards.join(", ")}</span>{p.support_level ? ` · ${t("rasikh.plans.level", { n: p.support_level })}` : ""}</li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}

