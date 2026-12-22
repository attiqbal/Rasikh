"use client";

// Lessons and resources (Rasikh B2), kept thin until the B12 design system lands.
// Teacher: the class's planned lessons, release to pupils, mark taught, plan a published lesson.
// Pupil: lessons released to the class (pupil text only), with read-aloud and, for Arabic, a
// diacritics toggle. Nothing here ranks anyone; the server decides what each person may see.

import { AskLesson, useCanAskLesson } from "@/components/ai-pupil";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { InkCanvas, useInkDraft } from "@/components/ui/ink-canvas";
import { newInkDocument } from "@/lib/ink";
import { useLocale, useT } from "@/components/i18n-provider";
import { LiveBoard, PresentPanel, SectionWorksheet, WorksheetPages } from "@/components/b2-ink";
import { ClassLetters } from "@/components/letters";
import { ApiError } from "@/lib/api";
import {
  lessonsApi, libraryApi, pick, safeHref, withVisibility, withoutDiacritics,
  type ClassPlan, type Folder, type Resource, type Content, type LessonSummary, type PupilLesson, type PupilLessonItem, type SimulationEmbed,
} from "@/lib/lessons";

const camel = (code: string) => code.replace(/_(\w)/g, (_m, c: string) => c.toUpperCase());


function today(): string {
  return new Date().toISOString().slice(0, 10);
}

// ---- teacher -----------------------------------------------------------------------------------

export function ClassLessonsSection({ classId, orgId, names = new Map() }: {
  classId: string; orgId: string; names?: Map<string, string>;
}) {
  const t = useT();
  const locale = useLocale();
  const [plans, setPlans] = useState<ClassPlan[] | null>(null);
  const [focus, setFocus] = useState<{ plan: string; view: "present" | "pages" } | null>(null);
  const [lessons, setLessons] = useState<LessonSummary[]>([]);
  const [chosen, setChosen] = useState("");
  const [day, setDay] = useState(today());
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const load = useCallback(() => {
    lessonsApi.plans(classId).then(setPlans, () => setError(t("rasikh.loadFailed")));
  }, [classId, t]);
  useEffect(() => {
    load();
    lessonsApi.forSchool(orgId).then((ls) => setLessons(ls.filter((l) => l.published_version && !l.archived)), () => setLessons([]));
  }, [load, orgId]);

  async function run(action: () => Promise<unknown>, ok: string) {
    setError(null);
    setDone(null);
    try { await action(); setDone(ok); load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    if (chosen) void run(() => lessonsApi.plan(classId, chosen, day), t("b2.teacher.planned"));
  }

  return (
    <section aria-labelledby="b2-lessons" className="flex flex-col gap-3">
      <h2 id="b2-lessons" className="text-2xl font-semibold text-heading">{t("b2.teacher.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b2.teacher.templateNote")}</p>
      <ErrorNote message={error} />
      <LiveStatus>{done}</LiveStatus>
      <Surface className="rounded-2xl p-5">
        {!plans ? <p className="text-muted-foreground">{t("common.loading")}</p> : plans.length === 0 ? (
          <p className="text-muted-foreground">{t("b2.teacher.noPlans")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {plans.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center justify-between gap-3">
                <span className="flex flex-col">
                  <span className="font-semibold text-heading">{p.title}</span>
                  <span className="text-sm text-muted-foreground">
                    {t("b2.teacher.planLine", { day: p.planned_for, status: t(`b2.status.${p.status}`) })}
                    {p.newer_version ? ` · ${t("b2.teacher.newerVersion")}` : ""}
                  </span>
                </span>
                <span className="flex flex-wrap gap-2">
                  <Btn tone="outline" aria-pressed={p.released_to_pupils}
                    onClick={() => run(() => lessonsApi.setPlan(classId, p.id, { released_to_pupils: !p.released_to_pupils }), t("b2.saved"))}>
                    {p.released_to_pupils ? t("b2.teacher.hideFromPupils") : t("b2.teacher.showToPupils")}
                  </Btn>
                  {p.status !== "taught" && (
                    <Btn tone="outline"
                      onClick={() => run(() => lessonsApi.setPlan(classId, p.id, { status: "taught" }), t("b2.saved"))}>
                      {t("b2.teacher.markTaught")}
                    </Btn>
                  )}
                  {(["present", "pages"] as const).map((view) => {
                    const on = focus?.plan === p.id && focus.view === view;
                    return (
                      <Btn key={view} tone="outline" aria-expanded={on}
                        onClick={() => setFocus(on ? null : { plan: p.id, view })}>
                        {t(view === "present" ? "b2.live.open" : "b2.ink.openPages")}
                      </Btn>
                    );
                  })}
                </span>
                {focus?.plan === p.id && (
                  <div className="w-full">
                    {focus.view === "present"
                      ? <PresentPanel classId={classId} plan={p} lang={locale} />
                      : <WorksheetPages classId={classId} plan={p} names={names} />}
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </Surface>
      <ClassLetters classId={classId} names={names} />
      <Surface className="rounded-2xl p-5">
        <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-sm">
            <span>{t("b2.teacher.lesson")}</span>
            <select value={chosen} onChange={(e) => setChosen(e.target.value)} className="target rounded-md border px-3">
              <option value="">{t("b2.teacher.choose")}</option>
              {lessons.map((l) => <option key={l.id} value={l.id}>{l.title}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span>{t("b2.teacher.day")}</span>
            <input type="date" value={day} onChange={(e) => setDay(e.target.value)} className="target rounded-md border px-3" />
          </label>
          <Btn type="submit" disabled={!chosen}>{t("b2.teacher.plan")}</Btn>
        </form>
      </Surface>
    </section>
  );
}

// ---- pupil -------------------------------------------------------------------------------------

export function PupilLessonsCard({ classId }: { classId: string }) {
  const t = useT();
  const [items, setItems] = useState<PupilLessonItem[] | null>(null);
  const [open, setOpen] = useState<PupilLesson | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { lessonsApi.mine(classId).then(setItems, () => setItems([])); }, [classId]);
  if (!items || items.length === 0) return null;

  async function show(id: string) {
    setError(null);
    try { setOpen(await lessonsApi.mineOne(classId, id)); } catch { setError(t("rasikh.loadFailed")); }
  }

  return (
    <Surface className="rounded-2xl p-5">
      <h3 className="mb-3 font-semibold text-heading">{t("b2.pupil.title")}</h3>
      <ErrorNote message={error} />
      <ul className="flex flex-col gap-2">
        {items.map((l) => (
          <li key={l.id}>
            <button type="button" className="target text-start underline" aria-expanded={open?.plan_id === l.id}
              onClick={() => (open?.plan_id === l.id ? setOpen(null) : show(l.id))}>
              {l.title}
            </button>
          </li>
        ))}
      </ul>
      {open && <LessonReader classId={classId} lesson={open} />}
    </Surface>
  );
}

function LessonReader({ classId, lesson }: { classId: string; lesson: PupilLesson }) {
  const t = useT();
  const canAsk = useCanAskLesson(classId);
  const locale = useLocale();
  const [marks, setMarks] = useState(true);
  const [writing, setWriting] = useState(false);
  const [page, setPage] = useState<string | null>(null);
  const [content, setContent] = useState<Record<string, Content>>({});
  const titles = new Map(lesson.resources.map((r) => [r.id, r.title]));

  async function openResource(id: string) {
    try {
      const c = await lessonsApi.mineResource(classId, lesson.plan_id, id);
      setContent((m) => ({ ...m, [id]: c }));
    } catch { /* the list stays; nothing to show */ }
  }

  return (
    <article aria-label={lesson.title} className="mt-4 flex flex-col gap-4 border-t pt-4">
      <div className="flex flex-wrap gap-2">
        <Btn tone="outline" aria-pressed={!marks} onClick={() => setMarks((m) => !m)}>
          {marks ? t("b2.pupil.hideMarks") : t("b2.pupil.showMarks")}
        </Btn>
        <Btn tone="outline" aria-pressed={writing} onClick={() => setWriting((w) => !w)}>
          {writing ? t("b2.pupil.closeNotes") : t("b2.pupil.writeNotes")}
        </Btn>
      </div>
      {writing && <LessonNotes planId={lesson.plan_id} lang={locale} />}
      <LiveBoard classId={classId} planId={lesson.plan_id} sections={lesson.sections}
        render={(s) => {
          const text = pick(s.pupil_text, locale);
          return text ? <p lang={text.lang} dir={text.lang === "ar" ? "rtl" : "ltr"} className="whitespace-pre-line text-lg leading-relaxed">{text.text}</p> : null;
        }} />
      {lesson.sections.map((s) => {
        const text = pick(s.pupil_text, locale);
        const sims = s.simulation_embeds ?? [];
        if (!text && s.resource_ids.length === 0 && sims.length === 0) return null;
        const shown = text ? (marks || text.lang !== "ar" ? text.text : withoutDiacritics(text.text)) : "";
        return (
          <section key={s.code} className="flex flex-col gap-2">
            <h4 className="font-semibold text-heading">{t(`b2.section.${camel(s.code)}`)}</h4>
            {text && (
              <>
                <p lang={text.lang} dir={text.lang === "ar" ? "rtl" : "ltr"} className="whitespace-pre-line text-lg leading-relaxed">{shown}</p>
                <ReadAloud text={text.text} lang={text.lang} />
              </>
            )}
            {s.resource_ids.map((rid) => (
              <div key={rid} className="flex flex-col gap-1">
                <button type="button" className="target w-fit text-start underline" onClick={() => openResource(rid)}>
                  {titles.get(rid) ?? t("b2.pupil.resource")}
                </button>
                <ContentView content={content[rid]} />
              </div>
            ))}
            {sims.map((sim, i) => <SimulationView key={`${sim.source}-${i}`} sim={sim} locale={locale} />)}
            <Btn tone="quiet" className="w-fit" aria-expanded={page === s.code} onClick={() => setPage(page === s.code ? null : s.code)}>
              {page === s.code ? t("b2.ink.closePage") : t("b2.ink.writeOnThis")}
            </Btn>
            {page === s.code && <SectionWorksheet classId={classId} planId={lesson.plan_id} section={s.code} lang={text?.lang ?? locale} />}
          </section>
        );
      })}
      {canAsk && (
        <AskLesson classId={classId} lessonId={lesson.lesson_id}
          sectionTitle={(id) => t(`b2.section.${camel(id)}`)} />
      )}
    </article>
  );
}

// An approved simulation (PhET or GeoGebra). The server builds the address, so it is never a
// free URL; the frame is sandboxed, sends no referrer and carries no pupil data. It loads only
// when the pupil opens it, so nothing is fetched from the outside site before that.
function SimulationView({ sim, locale }: { sim: SimulationEmbed; locale: "ar" | "en" }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const ar = locale === "ar";
  const title = pick(sim.title, locale)?.text ?? (ar ? sim.source_name.ar : sim.source_name.en);
  return (
    <div className="flex flex-col gap-2">
      <Btn tone="outline" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        {open ? t("b2.pupil.closeSimulation") : t("b2.pupil.openSimulation", { title })}
      </Btn>
      {open && (
        <>
          <iframe
            title={title}
            src={ar ? sim.url_ar : sim.url_en}
            className="aspect-[4/3] w-full rounded border"
            sandbox="allow-scripts allow-same-origin allow-popups"
            referrerPolicy="no-referrer"
            loading="lazy"
            allowFullScreen
          />
          <p className="text-sm text-muted">
            {t("b2.pupil.simulationFrom", { source: ar ? sim.source_name.ar : sim.source_name.en })}
          </p>
        </>
      )}
    </div>
  );
}

function ContentView({ content }: { content: Content | undefined }) {
  const t = useT();
  if (!content) return null;
  if (content.kind === "text") return <p className="whitespace-pre-line">{content.body}</p>;
  const href = safeHref(content.url);
  if (!href) return null;
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="w-fit underline">
      {content.kind === "file" ? t("b2.pupil.openFile", { name: content.file_name }) : t("b2.pupil.openLink")}
    </a>
  );
}

/** Reads the text aloud with the device's own voice; nothing is sent anywhere. */
function ReadAloud({ text, lang }: { text: string; lang: "ar" | "en" }) {
  const t = useT();
  const [speaking, setSpeaking] = useState(false);
  const can = typeof window !== "undefined" && "speechSynthesis" in window;
  useEffect(() => () => { if (can) window.speechSynthesis.cancel(); }, [can]);
  if (!can) return null;
  function toggle() {
    const synth = window.speechSynthesis;
    if (speaking) { synth.cancel(); setSpeaking(false); return; }
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang === "ar" ? "ar-QA" : "en-GB";
    u.rate = 0.9;
    u.onend = () => setSpeaking(false);
    synth.cancel();
    synth.speak(u);
    setSpeaking(true);
  }
  return (
    <Btn tone="outline" className="w-fit" aria-pressed={speaking} onClick={toggle}>
      {speaking ? t("b2.pupil.stopReading") : t("b2.pupil.readAloud")}
    </Btn>
  );
}

/** The pupil's own ink notes on this lesson. Kept on this device only (B12 offline draft); the
 * pupil's handwriting is personal data and is not sent to the server by this screen. */
function LessonNotes({ planId, lang }: { planId: string; lang: "ar" | "en" }) {
  const t = useT();
  const [doc, setDoc] = useInkDraft(`b2.lesson.${planId}`, () => newInkDocument({
    id: `b2-notes-${planId}`, width: 1024, height: 1400, dir: lang === "ar" ? "rtl" : "ltr",
    lang, background: lang === "ar" ? "arabicLines" : "lines",
  }));
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">{t("b2.pupil.notesPrivate")}</p>
      <InkCanvas value={doc} onChange={setDoc} label={t("b2.pupil.notesLabel")} height={360} />
    </div>
  );
}

// ---- teacher: the class's resources --------------------------------------------------------------

export function ClassResourcesSection({ classId, orgId, className: name }: { classId: string; orgId: string; className: string }) {
  const t = useT();
  const [folder, setFolder] = useState<Folder | null>(null);
  const [items, setItems] = useState<Resource[] | null>(null);
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const fs = await libraryApi.folders(orgId, classId);
      const f = fs[0] ?? null;
      setFolder(f);
      setItems(f ? await libraryApi.inFolder(orgId, f.id) : []);
    } catch { setError(t("rasikh.loadFailed")); }
  }, [classId, orgId, t]);
  useEffect(() => { void load(); }, [load]);

  async function run(action: () => Promise<unknown>, ok: string) {
    setError(null);
    setDone(null);
    try { await action(); setDone(ok); await load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  function addLink(e: FormEvent) {
    e.preventDefault();
    if (!safeHref(url) || !title.trim()) { setError(t("b2.resources.badLink")); return; }
    void run(async () => {
      const f = folder ?? await libraryApi.createClassFolder(orgId, classId, name);
      await libraryApi.addLink(f.id, { kind: "link", title: title.trim(), url, language: "ar", pupil_visible: false });
      setTitle(""); setUrl("");
    }, t("b2.resources.added"));
  }

  return (
    <section aria-labelledby="b2-resources" className="flex flex-col gap-3">
      <h2 id="b2-resources" className="text-2xl font-semibold text-heading">{t("b2.resources.title")}</h2>
      <ErrorNote message={error} />
      <LiveStatus>{done}</LiveStatus>
      <Surface className="rounded-2xl p-5">
        {!items ? <p className="text-muted-foreground">{t("common.loading")}</p> : items.length === 0 ? (
          <p className="text-muted-foreground">{t("b2.resources.none")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {items.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-3">
                <span className="flex flex-col">
                  <span className="font-semibold text-heading">{r.title}</span>
                  <span className="text-sm text-muted-foreground">
                    {t(`b2.resources.kind.${r.kind}`)}{r.untagged ? ` · ${t("b2.resources.untagged")}` : ""}
                  </span>
                </span>
                <Btn tone="outline" aria-pressed={r.pupil_visible}
                  onClick={() => run(() => libraryApi.setDetails(r.id, withVisibility(r, !r.pupil_visible)), t("b2.saved"))}>
                  {r.pupil_visible ? t("b2.teacher.hideFromPupils") : t("b2.teacher.showToPupils")}
                </Btn>
              </li>
            ))}
          </ul>
        )}
      </Surface>
      <Surface className="rounded-2xl p-5">
        <form onSubmit={addLink} className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-sm">
            <span>{t("b2.resources.linkTitle")}</span>
            <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} className="target rounded-md border px-3" />
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span>{t("b2.resources.linkUrl")}</span>
            <input type="url" dir="ltr" value={url} onChange={(e) => setUrl(e.target.value)} className="target rounded-md border px-3" />
          </label>
          <Btn type="submit">{t("b2.resources.addLink")}</Btn>
        </form>
      </Surface>
    </section>
  );
}
