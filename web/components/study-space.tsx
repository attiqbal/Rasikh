"use client";

// The study space (Rasikh's notebook): sources on one side, a chat that cites them in the
// middle, study tools on the other. Teachers build and share; pupils study what was shared.
// Every citation opens the passage it came from, with the quoted words marked, so anyone can
// check the AI. "Listen" is read aloud by the device's own voices: no audio leaves it.

import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { BookOpen, FileText, Headphones, Layers, ListChecks, Map as MapIcon, NotebookPen, Pause, Play, Plus, Quote, Search, Send, Sparkles, Trash2 } from "lucide-react";
import { Btn, IconBtn, LiveStatus, Segmented, Sheet, Surface } from "@/components/ui/primitives";
import { ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { lessonsApi, libraryApi, type ClassPlan, type Resource } from "@/lib/lessons";
import {
  MAX_PDF_BYTES, TOOL_KINDS, camelKey, toBase64, highlight, pickVoices, removeAt, setAt, studyApi, textFields,
  type Cite, type DueCards, type Insights, type Notebook, type NotebookSummary, type OutputInfo,
  type PassageRef, type SourceText, type ToolCite, type ToolKind, type Turn,
} from "@/lib/study";

type Lang = "ar" | "en";
type OpenCite = (c: Cite) => void;

const TOOL_ICON: Record<ToolKind, ReactNode> = {
  study_guide: <BookOpen aria-hidden className="size-5" />,
  flashcards: <Layers aria-hidden className="size-5" />,
  practice_questions: <ListChecks aria-hidden className="size-5" />,
  mind_map: <MapIcon aria-hidden className="size-5" />,
  listen: <Headphones aria-hidden className="size-5" />,
};

function useErr() {
  const t = useT();
  return useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 422) {
      const key = `notebook.refusal.${camelKey(String(e.message).split(":")[0])}`;
      const text = t(key);
      return text === key ? t("notebook.failed") : text;
    }
    return e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("notebook.failed");
  }, [t]);
}

// ---- the class's notebooks (teacher tab and pupil list) ---------------------------------------

export function ClassNotebooks({ classId, canCreate, hideWhenEmpty = false }: { classId: string; canCreate: boolean; hideWhenEmpty?: boolean }) {
  const t = useT();
  const locale = useLocale() as Lang;
  const err = useErr();
  const [list, setList] = useState<NotebookSummary[] | null>(null);
  const [title, setTitle] = useState("");
  const [lang, setLang] = useState<Lang>(locale);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { studyApi.list(classId).then(setList, (e) => setError(err(e))); }, [classId, err]);

  async function create() {
    if (!title.trim()) return;
    try {
      const n = await studyApi.create(classId, title.trim(), lang);
      window.location.href = `/app/study/${n.id}`;
    } catch (e) { setError(err(e)); }
  }

  if (hideWhenEmpty && (list === null || list.length === 0)) return null;
  return (
    <section aria-labelledby={`nb-list-${classId}`} className="flex flex-col gap-4">
      <div className="flex flex-col gap-1">
        <h2 id={`nb-list-${classId}`} className="text-2xl font-semibold text-heading">{t("notebook.listTitle")}</h2>
        <p className="text-muted-foreground">{canCreate ? t("notebook.listIntroTeacher") : t("notebook.listIntroPupil")}</p>
      </div>
      <ErrorNote message={error} />
      {canCreate && (
        <Surface level={2} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
          <label className="flex flex-1 flex-col gap-1">
            <span className="text-sm text-muted-foreground">{t("notebook.newTitle")}</span>
            <input value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)}
              placeholder={t("notebook.newPlaceholder")}
              className="min-h-11 rounded-md border border-border bg-background px-3 text-heading" />
          </label>
          <Segmented label={t("notebook.language")} value={lang} onChange={setLang}
            options={[{ value: "ar", label: t("notebook.lang.ar") }, { value: "en", label: t("notebook.lang.en") }]} />
          <Btn onClick={create} disabled={!title.trim()}><Plus aria-hidden className="size-4" />{t("notebook.create")}</Btn>
        </Surface>
      )}
      {list === null && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {list?.length === 0 && <p className="text-muted-foreground">{canCreate ? t("notebook.noneTeacher") : t("notebook.nonePupil")}</p>}
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {list?.map((n) => (
          <li key={n.id}>
            <a href={`/app/study/${n.id}`} className="block h-full">
              <Surface level={2} className="flex h-full flex-col gap-2 p-4 transition-colors hover:border-heading">
                <span className="flex items-center gap-2 text-lg font-semibold text-heading">
                  <NotebookPen aria-hidden className="size-5 shrink-0" />{n.title}
                </span>
                <span className="text-sm text-muted-foreground">{t("notebook.sourcesCount", { n: n.sources })}</span>
                {canCreate && (
                  <span className={`w-fit rounded-full px-2 text-xs ${n.shared ? "bg-primary text-primary-foreground" : "border border-border text-muted-foreground"}`}>
                    {n.shared ? t("notebook.sharedBadge") : t("notebook.privateBadge")}
                  </span>
                )}
              </Surface>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

// ---- one notebook -------------------------------------------------------------------------

type Pane = "sources" | "chat" | "studio";

export function NotebookScreen({ id }: { id: string }) {
  const t = useT();
  const locale = useLocale() as Lang;
  const err = useErr();
  const [nb, setNb] = useState<Notebook | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const [pane, setPane] = useState<Pane>("chat");
  const [cite, setCite] = useState<Cite | null>(null);
  const [insights, setInsights] = useState(false);

  const load = useCallback(() => studyApi.get(id, locale).then(setNb, (e) => setError(err(e))), [id, locale, err]);
  useEffect(() => { void load(); }, [load]);

  if (error && !nb) return <ErrorNote message={error} />;
  if (!nb) return <p className="text-muted-foreground">{t("common.loading")}</p>;

  async function update(body: Parameters<typeof studyApi.update>[1], done: string) {
    try { await studyApi.update(id, body); await load(); setStatus(done); } catch (e) { setError(err(e)); }
  }

  const titles = Object.fromEntries(nb.sources.map((s) => [s.id, s.title]));
  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="font-display text-4xl leading-tight text-heading">{nb.title}</h1>
          {nb.can_edit && (
            <span className={`rounded-full px-3 py-1 text-sm ${nb.shared ? "bg-primary text-primary-foreground" : "border border-border text-muted-foreground"}`}>
              {nb.shared ? t("notebook.sharedBadge") : t("notebook.privateBadge")}
            </span>
          )}
        </div>
        <p className="text-sm text-muted-foreground">
          {nb.ai.available ? t("notebook.aiOn") : t(`notebook.aiOff.${camelKey(nb.ai.reason ?? "not_available")}`)}
        </p>
        {nb.can_edit && (
          <div className="flex flex-wrap items-center gap-3">
            <Btn tone={nb.shared ? "outline" : "primary"} onClick={() => update({ shared: !nb.shared }, nb.shared ? t("notebook.unsharedNow") : t("notebook.sharedNow"))}>
              {nb.shared ? t("notebook.unshare") : t("notebook.share")}
            </Btn>
            <Segmented label={t("notebook.pupilMode")} value={nb.pupil_mode}
              onChange={(v) => update({ pupil_mode: v }, t(`notebook.mode.${v}Now`))}
              options={[{ value: "guide", label: t("notebook.mode.guide") },
                ...(nb.explain_mode_allowed || nb.pupil_mode === "explain" ? [{ value: "explain" as const, label: t("notebook.mode.explain") }] : [])]} />
            <Btn tone="quiet" onClick={() => setInsights(true)}>{t("notebook.insights.open")}</Btn>
          </div>
        )}
        {nb.can_edit && <p className="text-xs text-muted-foreground">{t(`notebook.mode.${nb.pupil_mode}Help`)}</p>}
        <ErrorNote message={error} />
        <LiveStatus>{status}</LiveStatus>
      </header>

      <div className="lg:hidden">
        <Segmented label={t("notebook.panes")} value={pane} onChange={setPane}
          options={[{ value: "sources", label: t("notebook.sources") }, { value: "chat", label: t("notebook.chat") }, { value: "studio", label: t("notebook.studio") }]} />
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className={`${pane === "sources" ? "" : "hidden"} lg:col-span-3 lg:block`}>
          <SourcesPane nb={nb} reload={load} onOpen={(c) => setCite(c)} />
        </div>
        <div className={`${pane === "chat" ? "" : "hidden"} lg:col-span-5 lg:block`}>
          <ChatPane nb={nb} onOpenCite={setCite} />
        </div>
        <div className={`${pane === "studio" ? "" : "hidden"} lg:col-span-4 lg:block`}>
          <StudioPane nb={nb} reload={load} onOpenCite={setCite} titles={titles} />
        </div>
      </div>

      <PassageSheet notebookId={id} cite={cite} onClose={() => setCite(null)} />
      {nb.can_edit && <InsightsSheet notebookId={id} open={insights} onClose={() => setInsights(false)} onOpenCite={setCite} />}
    </div>
  );
}

// ---- sources ------------------------------------------------------------------------------

function SourcesPane({ nb, reload, onOpen }: { nb: Notebook; reload: () => Promise<unknown>; onOpen: OpenCite }) {
  const t = useT();
  const err = useErr();
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function toggle(src: string, enabled: boolean) {
    try { await studyApi.setSource(nb.id, src, enabled); await reload(); } catch (e) { setError(err(e)); }
  }
  async function remove(src: string) {
    try { await studyApi.removeSource(nb.id, src); await reload(); } catch (e) { setError(err(e)); }
  }
  return (
    <Surface level={1} className="flex flex-col gap-3 p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-lg font-semibold text-heading">{t("notebook.sources")}</h2>
        {nb.can_edit && <IconBtn label={t("notebook.addSource")} onClick={() => setAdding(true)}><Plus aria-hidden className="size-5" /></IconBtn>}
      </div>
      <ErrorNote message={error} />
      {nb.sources.length === 0 && <p className="text-sm text-muted-foreground">{nb.can_edit ? t("notebook.noSourcesTeacher") : t("notebook.noSourcesPupil")}</p>}
      <ul className="flex flex-col gap-2">
        {nb.sources.map((s) => (
          <li key={s.id} className="flex items-start gap-2 rounded-md border border-hairline p-2">
            {nb.can_edit && (
              <input type="checkbox" checked={s.enabled} onChange={(e) => toggle(s.id, e.target.checked)}
                aria-label={t("notebook.useSource", { title: s.title })} className="mt-1 size-5 shrink-0" />
            )}
            <button type="button" onClick={() => onOpen({ source_id: s.id, passage: "p1", quote: "" })}
              className="flex min-h-11 flex-1 flex-col items-start text-start">
              <span className={`font-medium ${s.enabled ? "text-heading" : "text-muted-foreground line-through"}`}>{s.title}</span>
              <span className="text-xs text-muted-foreground">{t(`notebook.kind.${s.kind}`)} · {t("notebook.passages", { n: s.passages })}</span>
            </button>
            {nb.can_edit && <IconBtn label={t("notebook.removeSource", { title: s.title })} onClick={() => remove(s.id)}><Trash2 aria-hidden className="size-4" /></IconBtn>}
          </li>
        ))}
      </ul>
      {nb.can_edit && nb.shared && <p className="text-xs text-muted-foreground">{t("notebook.pupilsSeeSources")}</p>}
      {nb.can_edit && <AddSourceSheet nb={nb} open={adding} onClose={() => setAdding(false)} onAdded={async () => { setAdding(false); await reload(); }} />}
    </Surface>
  );
}

function AddSourceSheet({ nb, open, onClose, onAdded }: { nb: Notebook; open: boolean; onClose: () => void; onAdded: () => Promise<void> }) {
  const t = useT();
  const err = useErr();
  const [kind, setKind] = useState<"lesson" | "resource" | "note" | "pdf">("lesson");
  const [plans, setPlans] = useState<ClassPlan[] | null>(null);
  const [orgId, setOrgId] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [found, setFound] = useState<Resource[]>([]);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!open || plans) return;
    lessonsApi.plans(nb.class_id).then((ps) => setPlans(ps.filter((p) => p.released_to_pupils)), () => setPlans([]));
    import("@/lib/schools").then(({ schoolsApi }) => schoolsApi.klass(nb.class_id)).then((c) => setOrgId(c.organisation_id), () => setOrgId(null));
  }, [open, plans, nb.class_id]);

  const [busy, setBusy] = useState(false);
  async function add(payload: Parameters<typeof studyApi.addSource>[1]) {
    setError(null);
    setBusy(true);
    try { await studyApi.addSource(nb.id, payload); setTitle(""); setBody(""); await onAdded(); } catch (e) { setError(err(e)); }
    finally { setBusy(false); }
  }
  async function addPdf(file: File | undefined) {
    if (!file) return;
    if (file.size > MAX_PDF_BYTES) { setError(t("notebook.refusal.pdfTooLarge")); return; }
    const bytes = new Uint8Array(await file.arrayBuffer());
    await add({ kind: "pdf", title: title.trim() || file.name.replace(/\.pdf$/i, "").slice(0, 200), pdf_base64: toBase64(bytes) });
  }
  async function search() {
    if (!orgId || !q.trim()) return;
    try { setFound((await libraryApi.search(orgId, q.trim())).filter((r) => r.kind === "text")); } catch (e) { setError(err(e)); }
  }
  const lessons = useMemo(() => {
    const seen = new Set<string>();
    return (plans ?? []).filter((p) => (seen.has(p.lesson_id) ? false : (seen.add(p.lesson_id), true)));
  }, [plans]);

  return (
    <Sheet open={open} onClose={onClose} title={t("notebook.addSource")} wide>
      <div className="flex flex-col gap-4">
        <Segmented label={t("notebook.sourceKind")} value={kind} onChange={setKind}
          options={[{ value: "lesson", label: t("notebook.kind.lesson") }, { value: "resource", label: t("notebook.kind.resource") }, { value: "note", label: t("notebook.kind.note") }, { value: "pdf", label: t("notebook.kind.pdf") }]} />
        <ErrorNote message={error} />
        {kind === "lesson" && (
          <div className="flex flex-col gap-2">
            <p className="text-sm text-muted-foreground">{t("notebook.lessonHelp")}</p>
            {plans === null && <p className="text-muted-foreground">{t("common.loading")}</p>}
            {plans?.length === 0 && <p className="text-muted-foreground">{t("notebook.noReleasedLessons")}</p>}
            <ul className="flex flex-col gap-2">
              {lessons.map((p) => (
                <li key={p.lesson_id} className="flex items-center justify-between gap-2 rounded-md border border-hairline p-2">
                  <span>{p.title}</span>
                  <Btn tone="outline" onClick={() => add({ kind: "lesson", ref_id: p.lesson_id })}>{t("notebook.add")}</Btn>
                </li>
              ))}
            </ul>
          </div>
        )}
        {kind === "resource" && (
          <div className="flex flex-col gap-2">
            <p className="text-sm text-muted-foreground">{t("notebook.resourceHelp")}</p>
            <div className="flex gap-2">
              <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") void search(); }}
                aria-label={t("notebook.searchLibrary")} placeholder={t("notebook.searchLibrary")}
                className="min-h-11 flex-1 rounded-md border border-border bg-background px-3 text-heading" />
              <IconBtn label={t("notebook.searchLibrary")} onClick={search}><Search aria-hidden className="size-5" /></IconBtn>
            </div>
            <ul className="flex flex-col gap-2">
              {found.map((r) => (
                <li key={r.id} className="flex items-center justify-between gap-2 rounded-md border border-hairline p-2">
                  <span>{r.title}</span>
                  <Btn tone="outline" onClick={() => add({ kind: "resource", ref_id: r.id })}>{t("notebook.add")}</Btn>
                </li>
              ))}
            </ul>
          </div>
        )}
        {kind === "pdf" && (
          <div className="flex flex-col gap-2">
            <p className="text-sm text-muted-foreground">{t("notebook.pdf.help")}</p>
            <input value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} aria-label={t("notebook.noteTitle")} placeholder={t("notebook.noteTitle")}
              className="min-h-11 rounded-md border border-border bg-background px-3 text-heading" />
            <label className="flex flex-col gap-1 text-sm">
              <span>{t("notebook.pdf.choose")}</span>
              <input type="file" accept="application/pdf,.pdf" disabled={busy}
                onChange={(e) => { void addPdf(e.target.files?.[0]); e.target.value = ""; }}
                className="min-h-11 rounded-md border border-border bg-background p-2 text-heading" />
            </label>
            {busy && <p className="text-sm text-muted-foreground" role="status">{t("notebook.pdf.reading")}</p>}
          </div>
        )}
        {kind === "note" && (
          <div className="flex flex-col gap-2">
            <p className="text-sm text-muted-foreground">{t("notebook.noteHelp")}</p>
            <input value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} aria-label={t("notebook.noteTitle")} placeholder={t("notebook.noteTitle")}
              className="min-h-11 rounded-md border border-border bg-background px-3 text-heading" />
            <textarea value={body} maxLength={20000} onChange={(e) => setBody(e.target.value)} rows={10} aria-label={t("notebook.noteBody")} placeholder={t("notebook.noteBody")}
              className="rounded-md border border-border bg-background p-3 text-heading" />
            <Btn onClick={() => add({ kind: "note", title: title.trim() || undefined, body })} disabled={!body.trim()}>{t("notebook.add")}</Btn>
          </div>
        )}
      </div>
    </Sheet>
  );
}

function PassageSheet({ notebookId, cite, onClose }: { notebookId: string; cite: Cite | null; onClose: () => void }) {
  const t = useT();
  const [src, setSrc] = useState<SourceText | null>(null);
  const [failed, setFailed] = useState(false);
  const target = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    setSrc(null); setFailed(false);
    if (cite) studyApi.source(notebookId, cite.source_id).then(setSrc, () => setFailed(true));
  }, [notebookId, cite]);
  useEffect(() => { target.current?.scrollIntoView({ block: "center" }); }, [src]);
  return (
    <Sheet open={cite !== null} onClose={onClose} title={src?.title ?? t("notebook.source")} wide>
      {failed && <p className="text-muted-foreground">{t("notebook.sourceGone")}</p>}
      {!src && !failed && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {src && (
        <div className="flex max-h-[70vh] flex-col gap-3 overflow-y-auto">
          {src.passages.map((p) => {
            const here = cite?.passage === p.id && !!cite.quote;
            return (
              <p key={p.id} ref={cite?.passage === p.id ? target : undefined} dir="auto"
                className={`whitespace-pre-wrap rounded-md p-2 leading-relaxed ${here ? "bg-surface-3 ring-1 ring-primary" : ""}`}>
                <span className="me-2 text-xs text-muted-foreground">{p.page ? t("notebook.pdf.page", { n: p.page }) : p.id}</span>
                {(here ? highlight(p.text, cite.quote) : [{ text: p.text, hit: false }]).map((part, i) =>
                  part.hit ? <mark key={i} className="rounded bg-primary px-0.5 text-primary-foreground">{part.text}</mark> : <span key={i}>{part.text}</span>)}
              </p>
            );
          })}
        </div>
      )}
    </Sheet>
  );
}

function CiteChip({ n, cite, onOpen, title }: { n: number; cite: Cite; onOpen: OpenCite; title?: string }) {
  const t = useT();
  return (
    <button type="button" onClick={() => onOpen(cite)}
      title={`${title ?? cite.source_title ?? ""} · ${cite.passage}`}
      aria-label={t("notebook.openCite", { n, title: title ?? cite.source_title ?? "" })}
      className="mx-0.5 inline-flex min-h-7 min-w-7 items-center justify-center rounded-full border border-primary px-1.5 align-baseline text-xs font-semibold text-heading hover:bg-primary hover:text-primary-foreground">
      {n}
    </button>
  );
}

const toolCite = (c: ToolCite): Cite => ({ source_id: c.source, passage: c.passage, quote: c.quote });

// ---- chat ---------------------------------------------------------------------------------

function ChatPane({ nb, onOpenCite }: { nb: Notebook; onOpenCite: OpenCite }) {
  const t = useT();
  const locale = useLocale() as Lang;
  const err = useErr();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { studyApi.turns(nb.id).then(setTurns, () => setTurns([])); }, [nb.id]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [turns.length]);

  async function send() {
    const q = msg.trim();
    if (!q || busy) return;
    setBusy(true); setError(null);
    try { const turn = await studyApi.ask(nb.id, q, locale); setTurns((p) => [...p, turn]); setMsg(""); } catch (e) { setError(err(e)); } finally { setBusy(false); }
  }

  const starters = nb.can_edit ? ["starterTeacher1", "starterTeacher2"] : ["starterPupil1", "starterPupil2", "starterPupil3"];
  return (
    <Surface level={2} className="flex min-h-[28rem] flex-col gap-3 p-4">
      <h2 className="text-lg font-semibold text-heading">{t("notebook.chat")}</h2>
      <div className="flex flex-1 flex-col gap-4 overflow-y-auto" aria-live="polite">
        {turns.length === 0 && (
          <div className="flex flex-col gap-2">
            <p className="text-muted-foreground">{nb.can_edit ? t("notebook.chatIntroTeacher") : t(`notebook.chatIntroPupil.${nb.pupil_mode}`)}</p>
            <div className="flex flex-wrap gap-2">
              {starters.map((s) => (
                <Btn key={s} tone="outline" className="text-sm" onClick={() => setMsg(t(`notebook.${s}`))}>{t(`notebook.${s}`)}</Btn>
              ))}
            </div>
          </div>
        )}
        {turns.map((turn) => <TurnView key={turn.id} turn={turn} onOpenCite={onOpenCite} />)}
        <div ref={end} />
      </div>
      <ErrorNote message={error} />
      <div className="flex items-end gap-2">
        <textarea value={msg} maxLength={500} rows={2} onChange={(e) => setMsg(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(); } }}
          aria-label={t("notebook.askLabel")} placeholder={nb.ai.available ? t("notebook.askPlaceholder") : t("notebook.findPlaceholder")}
          dir="auto" className="min-h-11 flex-1 resize-none rounded-md border border-border bg-background p-3 text-heading" />
        <IconBtn label={busy ? t("notebook.thinking") : t("notebook.send")} tone="primary" onClick={send} disabled={busy || !msg.trim()}>
          {nb.ai.available ? <Send aria-hidden className="size-5 rtl:-scale-x-100" /> : <Search aria-hidden className="size-5" />}
        </IconBtn>
      </div>
      {nb.ai.available && <p className="text-xs text-muted-foreground">{nb.ai.notice}</p>}
    </Surface>
  );
}

function TurnView({ turn, onOpenCite }: { turn: Turn; onOpenCite: OpenCite }) {
  const t = useT();
  let n = 0;
  return (
    <article className="flex flex-col gap-2">
      {turn.question && <p dir="auto" className="ms-auto max-w-[85%] rounded-2xl bg-surface-3 px-4 py-2 text-heading">{turn.question}</p>}
      {turn.outcome === "safety" && (
        <p dir="auto" className="rounded-xl border border-primary p-3 text-heading">{turn.follow_up}</p>
      )}
      {turn.outcome === "served" && (
        <div className="flex flex-col gap-2">
          <ul className="flex flex-col gap-2">
            {turn.points.map((p, i) => (
              <li key={i} dir="auto" className="leading-relaxed">
                {p.text}{" "}
                {p.cites.map((c) => { n += 1; return <CiteChip key={`${c.source_id}-${c.passage}`} n={n} cite={c} onOpen={onOpenCite} />; })}
              </li>
            ))}
          </ul>
          {turn.follow_up && (
            <p dir="auto" className="flex items-start gap-2 rounded-xl bg-surface-3 p-3 text-heading">
              <Sparkles aria-hidden className="mt-1 size-4 shrink-0" />
              <span><span className="font-semibold">{turn.mode === "guide" ? t("notebook.yourTurn") : t("notebook.nextQuestion")}</span> {turn.follow_up}</span>
            </p>
          )}
        </div>
      )}
      {turn.outcome !== "served" && turn.outcome !== "safety" && (
        <div className="flex flex-col gap-2">
          <p className="text-sm text-muted-foreground">{t(`notebook.outcome.${camelKey(turn.outcome)}`)}</p>
          {turn.closest.map((c) => (
            <button key={`${c.source_id}-${c.passage}`} type="button" onClick={() => onOpenCite({ ...c, quote: "" })}
              className="flex flex-col items-start gap-1 rounded-md border border-hairline p-3 text-start hover:border-heading">
              <span className="flex items-center gap-1 text-xs text-muted-foreground"><Quote aria-hidden className="size-3" />{c.source_title} · {c.passage}</span>
              <span dir="auto" className="line-clamp-3">{c.text}</span>
            </button>
          ))}
        </div>
      )}
    </article>
  );
}

// ---- study tools --------------------------------------------------------------------------

function StudioPane({ nb, reload, onOpenCite, titles }: { nb: Notebook; reload: () => Promise<unknown>; onOpenCite: OpenCite; titles: Record<string, string> }) {
  const t = useT();
  const locale = useLocale() as Lang;
  const err = useErr();
  const [focus, setFocus] = useState("");
  const [busy, setBusy] = useState<ToolKind | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");

  async function make(kind: ToolKind) {
    setBusy(kind); setError(null);
    try {
      const o = await studyApi.makeTool(nb.id, kind, locale, focus);
      await reload();
      setStatus(t("notebook.toolReady", { kind: t(`notebook.tool.${camelKey(kind)}`) }));
      setOpen(o.id);
    } catch (e) { setError(err(e)); } finally { setBusy(null); }
  }

  return (
    <Surface level={1} className="flex flex-col gap-3 p-4">
      <h2 className="text-lg font-semibold text-heading">{t("notebook.studio")}</h2>
      {nb.can_edit && (
        <>
          <p className="text-sm text-muted-foreground">{t("notebook.studioHelp")}</p>
          <input value={focus} maxLength={600} onChange={(e) => setFocus(e.target.value)} aria-label={t("notebook.focus")} placeholder={t("notebook.focus")}
            className="min-h-11 rounded-md border border-border bg-background px-3 text-heading" />
          <div className="grid grid-cols-2 gap-2">
            {TOOL_KINDS.map((k) => (
              <Btn key={k} tone="outline" className="justify-start text-sm" onClick={() => make(k)} disabled={busy !== null || nb.sources.length === 0}>
                {TOOL_ICON[k]}{busy === k ? t("notebook.making") : t(`notebook.tool.${camelKey(k)}`)}
              </Btn>
            ))}
          </div>
        </>
      )}
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>
      {nb.outputs.length === 0 && <p className="text-sm text-muted-foreground">{nb.can_edit ? t("notebook.noToolsTeacher") : t("notebook.noToolsPupil")}</p>}
      <ul className="flex flex-col gap-2">
        {nb.outputs.map((o) => (
          <li key={o.id}>
            <button type="button" onClick={() => setOpen(o.id)} className="flex min-h-11 w-full items-center gap-3 rounded-md border border-hairline p-2 text-start hover:border-heading">
              {TOOL_ICON[o.kind]}
              <span className="flex flex-1 flex-col">
                <span className="font-medium text-heading">{t(`notebook.tool.${camelKey(o.kind)}`)}</span>
                {nb.can_edit && <span className="text-xs text-muted-foreground">{t(`notebook.status.${o.status}`)}</span>}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <ToolSheet id={open} canEdit={nb.can_edit} titles={titles} onClose={() => setOpen(null)} onChanged={reload} onOpenCite={(c) => { setOpen(null); onOpenCite(c); }} />
    </Surface>
  );
}

function ToolSheet({ id, canEdit, titles, onClose, onChanged, onOpenCite }: {
  id: string | null; canEdit: boolean; titles: Record<string, string>; onClose: () => void; onChanged: () => Promise<unknown>; onOpenCite: OpenCite;
}) {
  const t = useT();
  const err = useErr();
  const [out, setOut] = useState<OutputInfo | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    setOut(null); setEditing(false); setError(null);
    if (id) studyApi.tool(id).then((o) => { setOut(o); setDraft(o.content ?? null); }, (e) => setError(err(e)));
  }, [id, err]);

  async function act(fn: () => Promise<unknown>) {
    setError(null);
    try { await fn(); if (id) { const o = await studyApi.tool(id); setOut(o); setDraft(o.content ?? null); } await onChanged(); } catch (e) { setError(err(e)); }
  }

  const title = out ? t(`notebook.tool.${camelKey(out.kind)}`) : t("notebook.studio");
  return (
    <Sheet open={id !== null} onClose={onClose} title={title} wide>
      <div className="flex max-h-[75vh] flex-col gap-4 overflow-y-auto">
        <ErrorNote message={error} />
        {!out && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
        {out && canEdit && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-border px-3 py-1 text-sm">{t(`notebook.status.${out.status}`)}</span>
            {(out.status === "draft" || out.status === "withdrawn") && out.content && <Btn onClick={() => act(() => studyApi.share(out.id))}>{t("notebook.shareTool")}</Btn>}
            {out.status === "shared" && <Btn tone="outline" onClick={() => act(() => studyApi.withdraw(out.id))}>{t("notebook.withdrawTool")}</Btn>}
            {out.content && (out.status === "draft" || out.status === "shared") && (
              <Btn tone="quiet" onClick={() => setEditing((e) => !e)}>{editing ? t("notebook.preview") : t("notebook.edit")}</Btn>
            )}
            {!!out.dropped && <span className="text-xs text-muted-foreground">{t("notebook.dropped", { n: out.dropped })}</span>}
            {out.status === "failed" && <span className="text-sm text-muted-foreground">{t("notebook.toolFailed")}</span>}
          </div>
        )}
        {out?.content && editing && draft && (
          <ToolEditor content={draft} onChange={setDraft} onSave={() => act(async () => { await studyApi.editTool(out.id, draft); setEditing(false); })} />
        )}
        {out?.content && !editing && (
          <ToolView out={out} titles={{ ...titles, ...(out.source_titles ?? {}) }} onOpenCite={onOpenCite} pupil={!canEdit} />
        )}
        {out?.content && <p className="text-xs text-muted-foreground">{out.notice}</p>}
      </div>
    </Sheet>
  );
}

function ToolEditor({ content, onChange, onSave }: { content: Record<string, unknown>; onChange: (c: Record<string, unknown>) => void; onSave: () => void }) {
  const t = useT();
  const fields = textFields(content);
  const listOf = (path: (string | number)[]) => {
    const i = path.findIndex((p) => typeof p === "number");
    return i >= 0 ? path.slice(0, i + 1) : null;
  };
  let lastItem = "";
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">{t("notebook.editHelp")}</p>
      {fields.map((f) => {
        const item = listOf(f.path);
        const itemKey = item ? item.join(".") : "";
        const firstOfItem = item && itemKey !== lastItem;
        lastItem = itemKey;
        return (
          <div key={f.path.join(".")} className="flex flex-col gap-1">
            {firstOfItem && (
              <div className="flex justify-end">
                <Btn tone="quiet" className="text-xs" onClick={() => onChange(removeAt(content, item))}>{t("notebook.removeItem")}</Btn>
              </div>
            )}
            <textarea dir="auto" value={f.value} rows={Math.min(4, Math.ceil(f.value.length / 60) || 1)} aria-label={f.path.join(" ")}
              onChange={(e) => onChange(setAt(content, f.path, e.target.value))}
              className="rounded-md border border-border bg-background p-2 text-heading" />
          </div>
        );
      })}
      <Btn onClick={onSave}>{t("notebook.saveEdit")}</Btn>
    </div>
  );
}

type Item = { text?: string; cites?: ToolCite[] };

function Cites({ cites, titles, onOpenCite, start }: { cites?: ToolCite[]; titles: Record<string, string>; onOpenCite: OpenCite; start: number }) {
  return <>{(cites ?? []).map((c, i) => <CiteChip key={i} n={start + i} cite={toolCite(c)} title={titles[c.source]} onOpen={onOpenCite} />)}</>;
}

function ToolView({ out, titles, onOpenCite, pupil }: { out: OutputInfo; titles: Record<string, string>; onOpenCite: OpenCite; pupil: boolean }) {
  const c = out.content as Record<string, unknown>;
  switch (out.kind) {
    case "study_guide": return <GuideView c={c} titles={titles} onOpenCite={onOpenCite} pupil={pupil} />;
    case "flashcards": return <CardsView out={out} titles={titles} onOpenCite={onOpenCite} pupil={pupil} />;
    case "practice_questions": return <PracticeView c={c} titles={titles} onOpenCite={onOpenCite} />;
    case "mind_map": return <MindMapView c={c} titles={titles} onOpenCite={onOpenCite} />;
    case "listen": return <ListenView c={c} lang={out.language} titles={titles} onOpenCite={onOpenCite} />;
  }
}

function GuideView({ c, titles, onOpenCite, pupil }: { c: Record<string, unknown>; titles: Record<string, string>; onOpenCite: OpenCite; pupil: boolean }) {
  const t = useT();
  const sections = (c.sections ?? []) as { heading: string; points: Item[] }[];
  const terms = (c.key_terms ?? []) as { term: string; meaning: string; cites: ToolCite[] }[];
  return (
    <div dir="auto" className="flex flex-col gap-4">
      {typeof c.title === "string" && c.title && <h3 className="text-xl font-semibold text-heading">{c.title}</h3>}
      {sections.map((s, i) => (
        <section key={i} className="flex flex-col gap-1">
          <h4 className="font-semibold text-heading">{s.heading}</h4>
          <ul className="list-disc ps-5">
            {s.points.map((p, j) => <li key={j}>{p.text} <Cites cites={p.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></li>)}
          </ul>
        </section>
      ))}
      {terms.length > 0 && (
        <section className="flex flex-col gap-1">
          <h4 className="font-semibold text-heading">{t("notebook.keyTerms")}</h4>
          {!pupil && <p className="text-sm text-muted-foreground">{t("notebook.checkTerms")}</p>}
          <dl className="grid gap-2">
            {terms.map((k, i) => (
              <div key={i} className="rounded-md border border-hairline p-2">
                <dt className="font-medium text-heading">{k.term}</dt>
                <dd>{k.meaning} <Cites cites={k.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></dd>
                {!pupil && k.cites.map((s, j) => (
                  <dd key={j} className="mt-1 text-sm text-muted-foreground">{t("notebook.sourceSays")} <q>{s.quote}</q></dd>
                ))}
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}

function CardsView({ out, titles, onOpenCite, pupil }: { out: OutputInfo; titles: Record<string, string>; onOpenCite: OpenCite; pupil: boolean }) {
  const t = useT();
  const err = useErr();
  const cards = ((out.content ?? {}).cards ?? []) as { card_id: string; front: string; back: string; cites: ToolCite[] }[];
  const [due, setDue] = useState<DueCards | null>(null);
  const [flipped, setFlipped] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { if (pupil) studyApi.due(out.id).then(setDue, (e) => setError(err(e))); }, [pupil, out.id, err]);

  if (!pupil) {
    return (
      <ul className="grid gap-2 sm:grid-cols-2">
        {cards.map((c) => (
          <li key={c.card_id} dir="auto" className="flex flex-col gap-1 rounded-md border border-hairline p-3">
            <span className="font-medium text-heading">{c.front}</span>
            <span className="text-muted-foreground">{c.back} <Cites cites={c.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></span>
          </li>
        ))}
      </ul>
    );
  }
  async function rate(result: "knew" | "again") {
    const card = due?.due[0];
    if (!card) return;
    try {
      await studyApi.review(out.id, card.card_id, result);
      setFlipped(false);
      // Either way the card leaves today's pile: "knew" comes back later, "again" tomorrow.
      setDue((d) => d && { ...d, due: d.due.slice(1), later: d.later + 1 });
    } catch (e) { setError(err(e)); }
  }
  const card = due?.due[0];
  return (
    <div className="flex flex-col gap-3">
      <ErrorNote message={error} />
      {due && <p className="text-sm text-muted-foreground">{t("notebook.cardsDue", { n: due.due.length, total: due.total })}</p>}
      {due && !card && <p className="text-heading">{t("notebook.cardsDone")}</p>}
      {card && (
        <>
          <button type="button" onClick={() => setFlipped((f) => !f)} aria-label={flipped ? t("notebook.showFront") : t("notebook.showBack")}
            className="flex min-h-48 flex-col items-center justify-center gap-2 rounded-2xl border border-primary bg-surface-2 p-6 text-center text-xl text-heading">
            <span dir="auto">{flipped ? card.back : card.front}</span>
            {!flipped && <span className="text-xs text-muted-foreground">{t("notebook.tapToFlip")}</span>}
          </button>
          {flipped && (
            <div className="flex flex-wrap items-center gap-2">
              <Btn onClick={() => rate("knew")}>{t("notebook.knew")}</Btn>
              <Btn tone="outline" onClick={() => rate("again")}>{t("notebook.again")}</Btn>
              <Cites cites={card.cites} titles={titles} onOpenCite={onOpenCite} start={1} />
            </div>
          )}
          <p className="text-xs text-muted-foreground">{t("notebook.cardsPrivate")}</p>
        </>
      )}
    </div>
  );
}

function PracticeView({ c, titles, onOpenCite }: { c: Record<string, unknown>; titles: Record<string, string>; onOpenCite: OpenCite }) {
  const t = useT();
  const qs = (c.questions ?? []) as { question: string; look_for: string; cites: ToolCite[] }[];
  const [tries, setTries] = useState<Record<number, string>>({});
  const [shown, setShown] = useState<Record<number, boolean>>({});
  return (
    <ol className="flex list-decimal flex-col gap-4 ps-5">
      <p className="-ms-5 text-sm text-muted-foreground">{t("notebook.practiceHelp")}</p>
      {qs.map((q, i) => (
        <li key={i} className="flex flex-col gap-2">
          <span dir="auto" className="font-medium text-heading">{q.question}</span>
          <textarea dir="auto" rows={3} value={tries[i] ?? ""} onChange={(e) => setTries((p) => ({ ...p, [i]: e.target.value }))}
            aria-label={t("notebook.yourAnswer")} placeholder={t("notebook.yourAnswer")} className="rounded-md border border-border bg-background p-2 text-heading" />
          {shown[i] ? (
            <p dir="auto" className="rounded-md bg-surface-3 p-2">
              <span className="font-semibold">{t("notebook.lookFor")}</span> {q.look_for} <Cites cites={q.cites} titles={titles} onOpenCite={onOpenCite} start={1} />
            </p>
          ) : (
            <Btn tone="outline" className="w-fit text-sm" disabled={!(tries[i] ?? "").trim()} onClick={() => setShown((p) => ({ ...p, [i]: true }))}>{t("notebook.checkAgainst")}</Btn>
          )}
        </li>
      ))}
    </ol>
  );
}

function MindMapView({ c, titles, onOpenCite }: { c: Record<string, unknown>; titles: Record<string, string>; onOpenCite: OpenCite }) {
  const branches = (c.branches ?? []) as { label: string; cites: ToolCite[]; children: { label: string; cites: ToolCite[] }[] }[];
  return (
    <div dir="auto" className="flex flex-col items-center gap-4">
      <div className="rounded-full bg-primary px-6 py-3 text-lg font-semibold text-primary-foreground">{String(c.centre ?? "")}</div>
      <ul className="grid w-full gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {branches.map((b, i) => (
          <li key={i} className="flex flex-col gap-2 rounded-2xl border border-primary p-3">
            <span className="font-semibold text-heading">{b.label} <Cites cites={b.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></span>
            <ul className="flex flex-col gap-1 border-s-2 border-hairline ps-3">
              {b.children.map((k, j) => <li key={j}>{k.label} <Cites cites={k.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></li>)}
            </ul>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ListenView({ c, lang, titles, onOpenCite }: { c: Record<string, unknown>; lang: Lang; titles: Record<string, string>; onOpenCite: OpenCite }) {
  const t = useT();
  const lines = (c.lines ?? []) as { voice: "guide" | "learner"; text: string; cites: ToolCite[] }[];
  const [at, setAt] = useState<number | null>(null);
  const [supported, setSupported] = useState(true);
  const stop = useRef(false);
  useEffect(() => { setSupported(typeof window !== "undefined" && "speechSynthesis" in window); return () => { stop.current = true; window.speechSynthesis?.cancel(); }; }, []);

  function play(from = 0) {
    const synth = window.speechSynthesis;
    const pair = pickVoices(synth.getVoices(), lang);
    stop.current = false;
    synth.cancel();
    const say = (i: number) => {
      if (stop.current || i >= lines.length) { setAt(null); return; }
      setAt(i);
      const u = new SpeechSynthesisUtterance(lines[i].text);
      u.lang = lang === "ar" ? "ar-QA" : "en-GB";
      if (pair) u.voice = lines[i].voice === "guide" ? pair.guide : pair.learner;
      u.pitch = lines[i].voice === "guide" ? 1 : 1.2;
      u.onend = () => say(i + 1);
      synth.speak(u);
    };
    say(from);
  }
  function pause() { stop.current = true; window.speechSynthesis.cancel(); setAt(null); }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        {supported ? (
          at === null
            ? <Btn onClick={() => play(0)}><Play aria-hidden className="size-4 rtl:-scale-x-100" />{t("notebook.listenPlay")}</Btn>
            : <Btn tone="outline" onClick={pause}><Pause aria-hidden className="size-4" />{t("notebook.listenPause")}</Btn>
        ) : <p className="text-sm text-muted-foreground">{t("notebook.listenUnsupported")}</p>}
      </div>
      <p className="text-xs text-muted-foreground">{t("notebook.listenPrivacy")}</p>
      <ol className="flex flex-col gap-2">
        {lines.map((l, i) => (
          <li key={i} dir="auto" className={`flex flex-col rounded-xl p-2 ${l.voice === "guide" ? "bg-surface-2" : "ms-8 bg-surface-3"} ${at === i ? "ring-2 ring-primary" : ""}`}>
            <span className="text-xs font-semibold text-muted-foreground">{t(`notebook.voice.${l.voice}`)}</span>
            <span>{l.text} <Cites cites={l.cites} titles={titles} onOpenCite={onOpenCite} start={1} /></span>
            {supported && <button type="button" className="w-fit text-xs underline" onClick={() => play(i)}>{t("notebook.listenFromHere")}</button>}
          </li>
        ))}
      </ol>
    </div>
  );
}

// ---- for the teacher: what pupils needed ----------------------------------------------------

function InsightsSheet({ notebookId, open, onClose, onOpenCite }: { notebookId: string; open: boolean; onClose: () => void; onOpenCite: OpenCite }) {
  const t = useT();
  const err = useErr();
  const [ins, setIns] = useState<Insights | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { if (open) studyApi.insights(notebookId).then(setIns, (e) => setError(err(e))); }, [open, notebookId, err]);
  return (
    <Sheet open={open} onClose={onClose} title={t("notebook.insights.title")} wide>
      <div className="flex max-h-[75vh] flex-col gap-4 overflow-y-auto">
        <ErrorNote message={error} />
        {!ins && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
        {ins && (
          <>
            <p className="text-heading">{t("notebook.insights.summary", { q: ins.questions, p: ins.pupils })}</p>
            <section className="flex flex-col gap-2">
              <h3 className="font-semibold text-heading">{t("notebook.insights.unanswered")}</h3>
              <p className="text-sm text-muted-foreground">{t("notebook.insights.unansweredHelp")}</p>
              {ins.unanswered.length === 0 ? <p className="text-sm text-muted-foreground">{t("notebook.insights.none")}</p> : (
                <ul className="flex list-disc flex-col gap-1 ps-5">{ins.unanswered.map((u, i) => <li key={i} dir="auto">{u.question}</li>)}</ul>
              )}
            </section>
            <section className="flex flex-col gap-2">
              <h3 className="font-semibold text-heading">{t("notebook.insights.topPassages")}</h3>
              {ins.top_passages.length === 0 ? <p className="text-sm text-muted-foreground">{t("notebook.insights.none")}</p> : (
                <ul className="flex flex-col gap-2">
                  {ins.top_passages.map((p: PassageRef & { count: number }) => (
                    <li key={`${p.source_id}-${p.passage}`}>
                      <button type="button" onClick={() => { onClose(); onOpenCite({ ...p, quote: "" }); }} className="flex w-full flex-col items-start rounded-md border border-hairline p-2 text-start hover:border-heading">
                        <span className="text-xs text-muted-foreground"><FileText aria-hidden className="me-1 inline size-3" />{p.source_title} · {p.passage} · {t("notebook.insights.times", { n: p.count })}</span>
                        <span dir="auto" className="line-clamp-2">{p.text}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
            <section className="flex flex-col gap-2">
              <h3 className="font-semibold text-heading">{t("notebook.insights.hardCards")}</h3>
              <p className="text-sm text-muted-foreground">{t("notebook.insights.hardCardsHelp")}</p>
              {ins.hard_cards.length === 0 ? <p className="text-sm text-muted-foreground">{t("notebook.insights.none")}</p> : (
                <ul className="flex list-disc flex-col gap-1 ps-5">{ins.hard_cards.map((h) => <li key={`${h.output_id}-${h.card_id}`} dir="auto">{t("notebook.insights.hardCard", { front: h.front, n: h.pupils })}</li>)}</ul>
              )}
            </section>
          </>
        )}
      </div>
    </Sheet>
  );
}
