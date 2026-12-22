"use client";

// Handwriting that is kept on the server (Rasikh B2, item 30): a pupil's worksheet page on a
// lesson section, the teacher's live pen marks on the section they are showing the class, and the
// teacher's view of the pupils' pages. Pages are never marked, scored or reported; a teacher
// opening a pupil's page is written to the pupil's access log.

import { useCallback, useEffect, useRef, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { InkCanvas } from "@/components/ui/ink-canvas";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { newInkDocument, packInk, unpackInk, type InkDocument } from "@/lib/ink";
import { useLiveRefresh } from "@/lib/live-refresh";
import { inkApi, pick, studioApi, type ClassPlan, type InkSummary, type PupilSection, type StudioSection } from "@/lib/lessons";

const camel = (code: string) => code.replace(/_(\w)/g, (_m, c: string) => c.toUpperCase());
const SAVE_AFTER_MS = 1500;
const LIVE_POLL_MS = 3000;

/** Saves `doc` a moment after the last change; one save in flight at a time, the latest wins. */
function useDebouncedSave(save: (doc: InkDocument) => Promise<unknown>) {
  const [state, setState] = useState<"idle" | "saving" | "saved" | "failed">("idle");
  const timer = useRef<number | null>(null);
  const latest = useRef<InkDocument | null>(null);
  const busy = useRef(false);
  const fn = useRef(save);
  fn.current = save;
  const flush = useCallback(async () => {
    if (busy.current || !latest.current) return;
    const doc = latest.current;
    latest.current = null;
    busy.current = true;
    setState("saving");
    try {
      await fn.current(doc);
      setState("saved");
    } catch {
      setState("failed");
    } finally {
      busy.current = false;
      if (latest.current) void flush();
    }
  }, []);
  const queue = useCallback((doc: InkDocument) => {
    latest.current = doc;
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => void flush(), SAVE_AFTER_MS);
  }, [flush]);
  useEffect(() => () => { if (timer.current) window.clearTimeout(timer.current); }, []);
  return [state, queue] as const;
}

function SaveNote({ state }: { state: "idle" | "saving" | "saved" | "failed" }) {
  const t = useT();
  if (state === "idle") return null;
  return (
    <LiveStatus>
      <span className={state === "failed" ? "text-sm text-danger" : "text-sm text-muted-foreground"}>
        {t(`b2.ink.${state}`)}
      </span>
    </LiveStatus>
  );
}

const blankPage = (id: string, lang: "ar" | "en", lined: boolean) => newInkDocument({
  id, width: 1024, height: 900, dir: lang === "ar" ? "rtl" : "ltr", lang,
  background: lined ? (lang === "ar" ? "arabicLines" : "lines") : "blank",
});

// ---- pupil: a worksheet page on one section ---------------------------------------------------

export function SectionWorksheet({ classId, planId, section, lang }: {
  classId: string; planId: string; section: string; lang: "ar" | "en";
}) {
  const t = useT();
  const [doc, setDoc] = useState<InkDocument | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [state, queue] = useDebouncedSave((d) => inkApi.savePage(classId, planId, section, packInk(d)));
  useEffect(() => {
    let live = true;
    inkApi.myPage(classId, planId, section).then(
      (p) => { if (live) setDoc(unpackInk(p.ink)); },
      (e) => {
        if (!live) return;
        if (e instanceof ApiError && e.status === 404) setDoc(blankPage(`ws-${planId}-${section}`, lang, true));
        else setError(t("rasikh.loadFailed"));
      });
    return () => { live = false; };
  }, [classId, planId, section, lang, t]);
  if (error) return <ErrorNote message={error} />;
  if (!doc) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">{t("b2.ink.teacherSees")}</p>
      <InkCanvas value={doc} label={t("b2.ink.pageLabel", { section: t(`b2.section.${camel(section)}`) })} height={360}
        onChange={(d) => { setDoc(d); queue(d); }} />
      <SaveNote state={state} />
    </div>
  );
}

// ---- pupil: what the teacher is showing now, with their pen marks ------------------------------

export function LiveBoard({ classId, planId, sections, render }: {
  classId: string; planId: string; sections: PupilSection[];
  /** Draws the section's pupil text, so the board matches the lesson the pupil is reading. */
  render: (s: PupilSection) => React.ReactNode;
}) {
  const t = useT();
  const [state, setState] = useState<{ seq: number; section: string | null; ink: InkDocument | null } | null>(null);
  const seq = useRef<number | undefined>(undefined);
  const poll = useCallback(() => {
    inkApi.myLive(classId, planId, seq.current).then((s) => {
      seq.current = s.seq;
      if (!s.changed) return;
      setState({ seq: s.seq, section: s.section, ink: s.ink ? unpackInk(s.ink) : null });
    }, () => { /* the lesson stays readable; the board shows again on the next poll */ });
  }, [classId, planId]);
  useEffect(() => { seq.current = undefined; poll(); }, [poll]);
  useLiveRefresh(poll, LIVE_POLL_MS);
  if (!state?.section) return null;
  const shown = sections.find((s) => s.code === state.section);
  return (
    <Surface className="flex flex-col gap-2 rounded-2xl border-2 border-primary p-4" aria-live="polite">
      <h4 className="font-semibold text-heading">
        {t("b2.live.nowShowing", { section: t(`b2.section.${camel(state.section)}`) })}
      </h4>
      {shown && render(shown)}
      {state.ink && (
        <InkCanvas key={state.seq} value={state.ink} onChange={() => {}} readOnly
          label={t("b2.live.teacherMarks")} height={320} />
      )}
    </Surface>
  );
}

// ---- teacher: show a section to the class and write on it --------------------------------------

export function PresentPanel({ classId, plan, lang }: { classId: string; plan: ClassPlan; lang: "ar" | "en" }) {
  const t = useT();
  const [sections, setSections] = useState<StudioSection[] | null>(null);
  const [showing, setShowing] = useState<string | null>(null);
  const [doc, setDoc] = useState<InkDocument | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [state, queue] = useDebouncedSave((d) =>
    showing ? inkApi.annotate(classId, plan.id, showing, packInk(d)) : Promise.resolve());

  useEffect(() => {
    studioApi.view(plan.lesson_id, plan.version).then((v) => setSections(v.sections),
      () => setError(t("rasikh.loadFailed")));
    inkApi.live(classId, plan.id).then((s) => setShowing(s.section), () => {});
  }, [classId, plan.id, plan.lesson_id, plan.version, t]);

  // The marks already on the section being shown (they stay when the teacher comes back to it).
  useEffect(() => {
    if (!showing) { setDoc(null); return; }
    inkApi.live(classId, plan.id, { section: showing }).then(
      (s) => setDoc(s.ink ? unpackInk(s.ink) : blankPage(`live-${plan.id}-${showing}`, lang, false)),
      () => setError(t("rasikh.loadFailed")));
  }, [classId, plan.id, showing, lang, t]);

  const shownText = pick(sections?.find((x) => x.code === showing)?.pupil_text, lang);

  async function show(code: string | null) {
    setError(null);
    try { setShowing((await inkApi.present(classId, plan.id, code)).section); }
    catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.loadFailed")); }
  }

  return (
    <Surface className="flex flex-col gap-3 rounded-2xl p-5">
      <h3 className="font-semibold text-heading">{t("b2.live.title", { title: plan.title })}</h3>
      <p className="text-sm text-muted-foreground">{t("b2.live.note")}</p>
      <ErrorNote message={error} />
      {sections && (
        <div className="flex flex-wrap gap-2" role="group" aria-label={t("b2.live.chooseSection")}>
          {sections.map(({ code: c }) => (
            <Btn key={c} tone={showing === c ? "primary" : "outline"} aria-pressed={showing === c} onClick={() => show(c)}>
              {t(`b2.section.${camel(c)}`)}
            </Btn>
          ))}
          {showing && <Btn tone="quiet" onClick={() => show(null)}>{t("b2.live.stop")}</Btn>}
        </div>
      )}
      {showing && doc && (
        <>
          {shownText && (
            <p lang={shownText.lang} dir={shownText.lang === "ar" ? "rtl" : "ltr"} className="whitespace-pre-line text-lg leading-relaxed">{shownText.text}</p>
          )}
          <InkCanvas key={showing} value={doc} label={t("b2.live.marksLabel")} height={420}
            onChange={(d) => { setDoc(d); queue(d); }} />
          <SaveNote state={state} />
        </>
      )}
    </Surface>
  );
}

// ---- teacher: the pupils' pages ---------------------------------------------------------------

export function PupilPages({ items, names, open, sectionLabel }: {
  items: InkSummary[]; names: Map<string, string>;
  open: (pupil: string, ref: string) => Promise<InkDocument>;
  sectionLabel: (ref: string) => string;
}) {
  const t = useT();
  const [shown, setShown] = useState<{ key: string; doc: InkDocument } | null>(null);
  const [error, setError] = useState<string | null>(null);
  if (items.length === 0) return <p className="text-muted-foreground">{t("b2.ink.nonePupils")}</p>;
  async function view(i: InkSummary) {
    const key = `${i.pupil_id}/${i.ref}`;
    if (shown?.key === key) { setShown(null); return; }
    setError(null);
    try { setShown({ key, doc: await open(i.pupil_id, i.ref) }); } catch { setError(t("rasikh.loadFailed")); }
  }
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">{t("b2.ink.logged")}</p>
      <ErrorNote message={error} />
      <ul className="flex flex-col gap-2">
        {items.map((i) => {
          const key = `${i.pupil_id}/${i.ref}`;
          const name = names.get(i.pupil_id) ?? t("b2.ink.aPupil");
          return (
            <li key={key} className="flex flex-col gap-2">
              <button type="button" className="target w-fit text-start underline" aria-expanded={shown?.key === key}
                onClick={() => view(i)}>
                {t("b2.ink.pageLine", { name, section: sectionLabel(i.ref), strokes: i.strokes })}
                {i.tries > 1 ? ` · ${t("b2.letters.tries", { n: i.tries })}` : ""}
              </button>
              {shown?.key === key && (
                <InkCanvas value={shown.doc} onChange={() => {}} readOnly height={320}
                  label={t("b2.ink.pupilPageLabel", { name })} />
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export function WorksheetPages({ classId, plan, names }: { classId: string; plan: ClassPlan; names: Map<string, string> }) {
  const t = useT();
  const [items, setItems] = useState<InkSummary[] | null>(null);
  useEffect(() => { inkApi.classPages(classId, plan.id).then(setItems, () => setItems([])); }, [classId, plan.id]);
  return (
    <Surface className="flex flex-col gap-3 rounded-2xl p-5">
      <h3 className="font-semibold text-heading">{t("b2.ink.pagesTitle", { title: plan.title })}</h3>
      {!items ? <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <PupilPages items={items} names={names} sectionLabel={(r) => t(`b2.section.${camel(r)}`)}
          open={async (pupil, ref) => unpackInk((await inkApi.pupilPage(classId, plan.id, pupil, ref)).ink)} />
      )}
    </Surface>
  );
}
