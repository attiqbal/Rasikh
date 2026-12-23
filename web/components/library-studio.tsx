"use client";

// The school's resource library (Rasikh 2031 B2, item 30): folders for the school, each class
// and each teacher; search in Arabic and English by words, subject, kind and language; add links,
// text and files; edit details and tags; new versions that keep the old ones; move and archive.
// Pupils see a resource only when it is in their class and marked visible.

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn, LiveStatus } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { when } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { TagPicker } from "@/components/tag-picker";
import { camelKey } from "@/lib/ai";
import { LESSON_SUBJECTS, StandardsPicker } from "@/components/lesson-studio";
import {
  libraryApi, libraryStudioApi, safeHref,
  type Content, type FolderRow, type LibraryResource, type ResourceVersion,
} from "@/lib/lessons";

type Lang = "ar" | "en" | "both";
type Filters = { q: string; subject: string; kind: string; language: string };

export function LibraryStudio({ org }: { org: string }) {
  const t = useT();
  const [folders, setFolders] = useState<FolderRow[] | null>(null);
  const [folder, setFolder] = useState<string>("");
  const [filters, setFilters] = useState<Filters>({ q: "", subject: "", kind: "", language: "" });
  const [rows, setRows] = useState<LibraryResource[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const fail = useCallback((e: unknown) => setError(e instanceof ApiError && e.status === 422 && typeof e.message === "string" ? e.message : t("rasikh.saveFailed")), [t]);

  const loadFolders = useCallback(() => {
    libraryStudioApi.folders(org).then((f) => { setFolders(f); setFolder((x) => x || f.find((y) => y.scope === "school")?.id || f[0]?.id || ""); },
      () => setError(t("rasikh.loadFailed")));
  }, [org, t]);
  useEffect(loadFolders, [loadFolders]);
  const searching = Boolean(filters.q || filters.subject || filters.kind || filters.language);
  const load = useCallback(() => {
    if (!searching && !folder) { setRows([]); return; }
    libraryStudioApi.search(org, { ...filters, folder_id: searching ? undefined : folder }).then(setRows, () => setError(t("rasikh.loadFailed")));
  }, [org, folder, filters, searching, t]);
  useEffect(load, [load]);

  async function act(fn: () => Promise<unknown>, ok: string) {
    setError(null);
    try { await fn(); setStatus(ok); load(); } catch (e) { fail(e); }
  }

  const byScope = (s: FolderRow["scope"]) => (folders ?? []).filter((f) => f.scope === s);
  const current = folders?.find((f) => f.id === folder);
  return (
    <div className="flex flex-col gap-6">
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>
      <SearchBar filters={filters} onChange={setFilters} />
      <div className="grid gap-6 lg:grid-cols-[18rem_1fr]">
        <nav aria-label={t("b2.library.folders")} className="flex flex-col gap-4">
          {(["school", "class", "personal"] as const).map((scope) => (
            <div key={scope}>
              <h2 className="mb-1 text-sm font-semibold text-muted-foreground">{t(`b2.library.scope.${scope}`)}</h2>
              <ul className="flex flex-col">
                {byScope(scope).map((f) => (
                  <li key={f.id}>
                    <button type="button" aria-current={f.id === folder && !searching ? "true" : undefined}
                      onClick={() => { setFolder(f.id); setFilters({ q: "", subject: "", kind: "", language: "" }); }}
                      className={`min-h-11 w-full rounded-sm px-3 text-start ${f.id === folder && !searching ? "bg-surface-3 font-medium text-heading" : "hover:bg-surface-2"}`}>
                      {f.parent_id ? "↳ " : ""}{f.name}
                    </button>
                  </li>
                ))}
                {byScope(scope).length === 0 && <li className="px-3 text-sm text-muted-foreground">{t("b2.library.noFolders")}</li>}
              </ul>
            </div>
          ))}
          <NewFolder onMake={(scope, name) => act(async () => { const f = await libraryStudioApi.createFolder(org, scope, name, undefined); loadFolders(); setFolder(f.id); }, t("b2.library.folderMade"))} />
          {current && current.mine && (
            <FolderActions folder={current}
              onRename={(name) => act(async () => { await libraryStudioApi.rename(current.id, name); loadFolders(); }, t("b2.library.renamed"))}
              onArchive={() => act(async () => { await libraryStudioApi.archiveFolder(current.id); setFolder(""); loadFolders(); }, t("b2.library.folderArchived"))} />
          )}
        </nav>
        <div className="flex flex-col gap-4">
          <h2 className="text-2xl font-semibold text-heading">{searching ? t("b2.library.results") : current?.name ?? ""}</h2>
          {!searching && folder && <AddResource folderId={folder} onDone={(ok) => { setStatus(ok); load(); }} onError={fail} />}
          {!rows ? <p className="text-muted-foreground">{t("common.loading")}</p>
            : rows.length === 0 ? <p className="text-muted-foreground">{t(searching ? "b2.library.noResults" : "b2.library.emptyFolder")}</p> : (
              <ul className="flex flex-col gap-2">
                {rows.filter((r) => !r.archived).map((r) => (
                  <li key={r.id}>
                    <ResourceRow r={r} org={org} folders={folders ?? []} expanded={open === r.id} onToggle={() => setOpen(open === r.id ? null : r.id)}
                      act={act} onError={fail} />
                  </li>
                ))}
              </ul>
            )}
        </div>
      </div>
    </div>
  );
}

function SearchBar({ filters, onChange }: { filters: Filters; onChange: (f: Filters) => void }) {
  const t = useT();
  const [q, setQ] = useState(filters.q);
  useEffect(() => setQ(filters.q), [filters.q]);
  const sel = "min-h-11 rounded-sm border border-border bg-surface-1 px-3";
  return (
    <form role="search" onSubmit={(e) => { e.preventDefault(); onChange({ ...filters, q }); }} className="flex flex-wrap items-end gap-3">
      <div className="min-w-56 flex-1"><Field label={t("b2.library.search")} value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.studio.subject")}</span>
        <select className={sel} value={filters.subject} onChange={(e) => onChange({ ...filters, q, subject: e.target.value })}>
          <option value="">{t("b2.library.any")}</option>
          {LESSON_SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${camelKey(s)}`)}</option>)}
        </select>
      </label>
      <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.library.kindLabel")}</span>
        <select className={sel} value={filters.kind} onChange={(e) => onChange({ ...filters, q, kind: e.target.value })}>
          <option value="">{t("b2.library.any")}</option>
          {(["file", "link", "text"] as const).map((k) => <option key={k} value={k}>{t(`b2.resources.kind.${k}`)}</option>)}
        </select>
      </label>
      <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.studio.language")}</span>
        <select className={sel} value={filters.language} onChange={(e) => onChange({ ...filters, q, language: e.target.value })}>
          <option value="">{t("b2.library.any")}</option>
          <option value="ar">{t("b9.copilot.arabic")}</option>
          <option value="en">{t("b9.copilot.english")}</option>
        </select>
      </label>
      <Btn type="submit">{t("b2.library.find")}</Btn>
      {(filters.q || filters.subject || filters.kind || filters.language) && (
        <Btn tone="outline" onClick={() => onChange({ q: "", subject: "", kind: "", language: "" })}>{t("b2.library.clear")}</Btn>
      )}
    </form>
  );
}

function NewFolder({ onMake }: { onMake: (scope: "school" | "personal", name: string) => void }) {
  const t = useT();
  const [name, setName] = useState("");
  const [scope, setScope] = useState<"school" | "personal">("personal");
  return (
    <form className="flex flex-col gap-2 border-t border-border pt-3" onSubmit={(e) => { e.preventDefault(); if (name.trim()) { onMake(scope, name.trim()); setName(""); } }}>
      <Field label={t("b2.library.newFolder")} value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
      <select aria-label={t("b2.library.folderFor")} value={scope} onChange={(e) => setScope(e.target.value as "school" | "personal")} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
        <option value="personal">{t("b2.library.scope.personal")}</option>
        <option value="school">{t("b2.library.scope.school")}</option>
      </select>
      <Btn type="submit" tone="outline" disabled={!name.trim()}>{t("b2.library.makeFolder")}</Btn>
    </form>
  );
}

function FolderActions({ folder, onRename, onArchive }: { folder: FolderRow; onRename: (n: string) => void; onArchive: () => void }) {
  const t = useT();
  const [name, setName] = useState(folder.name);
  useEffect(() => setName(folder.name), [folder.name]);
  return (
    <div className="flex flex-col gap-2 border-t border-border pt-3">
      <Field label={t("b2.library.renameLabel")} value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
      <div className="flex flex-wrap gap-2">
        <Btn tone="outline" disabled={!name.trim() || name === folder.name} onClick={() => onRename(name.trim())}>{t("b2.library.rename")}</Btn>
        <Btn tone="danger" onClick={onArchive}>{t("b2.library.archiveFolder")}</Btn>
      </div>
    </div>
  );
}

function AddResource({ folderId, onDone, onError }: { folderId: string; onDone: (msg: string) => void; onError: (e: unknown) => void }) {
  const t = useT();
  const locale = useLocale();
  const [kind, setKind] = useState<"link" | "text" | "file">("link");
  const [title, setTitle] = useState("");
  const [language, setLanguage] = useState<Lang>(locale === "en" ? "en" : "ar");
  const [url, setUrl] = useState("");
  const [body, setBody] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      if (kind === "file" && file) await libraryStudioApi.upload(folderId, file, title || file.name, language);
      else await libraryApi.addLink(folderId, { kind: kind === "file" ? "link" : kind, title, language, pupil_visible: false, url: kind === "link" ? url : undefined, body: kind === "text" ? body : undefined });
      setTitle(""); setUrl(""); setBody(""); setFile(null);
      onDone(t("b2.library.added"));
    } catch (err) { onError(err); } finally { setBusy(false); }
  }
  return (
    <details className="rounded-md border border-border p-3">
      <summary className="min-h-11 cursor-pointer content-center font-medium text-heading">{t("b2.library.add")}</summary>
      <form onSubmit={submit} className="mt-3 flex flex-col gap-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.library.kindLabel")}</span>
            <select value={kind} onChange={(e) => setKind(e.target.value as typeof kind)} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
              {(["link", "text", "file"] as const).map((k) => <option key={k} value={k}>{t(`b2.resources.kind.${k}`)}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.studio.language")}</span>
            <select value={language} onChange={(e) => setLanguage(e.target.value as Lang)} className="min-h-11 rounded-sm border border-border bg-surface-1 px-3">
              <option value="ar">{t("b9.copilot.arabic")}</option><option value="en">{t("b9.copilot.english")}</option><option value="both">{t("b2.studio.both")}</option>
            </select>
          </label>
          <div className="min-w-56 flex-1"><Field label={t("b2.resources.linkTitle")} required={kind !== "file"} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} /></div>
        </div>
        {kind === "link" && <Field label={t("b2.resources.linkUrl")} type="url" required dir="ltr" value={url} onChange={(e) => setUrl(e.target.value)} />}
        {kind === "text" && (
          <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.library.textBody")}</span>
            <textarea required rows={6} maxLength={20000} value={body} onChange={(e) => setBody(e.target.value)} className="rounded-sm border border-border bg-background p-3" />
          </label>
        )}
        {kind === "file" && (
          <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.library.chooseFile")}</span>
            <input type="file" required onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="min-h-11 w-full max-w-full" />
          </label>
        )}
        <p className="text-xs text-muted-foreground">{t("b2.library.hiddenFirst")}</p>
        <Btn type="submit" disabled={busy} className="w-fit">{t("b2.library.addButton")}</Btn>
      </form>
    </details>
  );
}

function ResourceRow({ r, org, folders, expanded, onToggle, act, onError }: {
  r: LibraryResource; org: string; folders: FolderRow[]; expanded: boolean; onToggle: () => void;
  act: (fn: () => Promise<unknown>, ok: string) => Promise<void>; onError: (e: unknown) => void;
}) {
  const t = useT();
  const locale = useLocale();
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button type="button" aria-expanded={expanded} onClick={onToggle} className="min-h-11 text-start font-medium text-heading underline-offset-4 hover:underline">{r.title}</button>
        <span className="text-sm text-muted-foreground">
          {t(`b2.resources.kind.${r.kind}`)} · v{r.latest_version} · {when(r.updated_at, locale)}
          {r.pupil_visible ? ` · ${t("b2.library.visible")}` : ` · ${t("b2.library.hidden")}`}
          {r.untagged ? ` · ${t("b2.resources.untagged")}` : ""}
        </span>
      </div>
      {expanded && <ResourceDetail r={r} org={org} folders={folders} act={act} onError={onError} />}
    </Card>
  );
}

function ResourceDetail({ r, org, folders, act, onError }: {
  r: LibraryResource; org: string; folders: FolderRow[];
  act: (fn: () => Promise<unknown>, ok: string) => Promise<void>; onError: (e: unknown) => void;
}) {
  const t = useT();
  const locale = useLocale();
  const [versions, setVersions] = useState<ResourceVersion[]>([]);
  const [content, setContent] = useState<Content | null>(null);
  const [title, setTitle] = useState(r.title);
  const [description, setDescription] = useState(r.description ?? "");
  const [subject, setSubject] = useState(r.subject ?? "");
  const [gmin, setGmin] = useState<number | "">(r.grade_min ?? "");
  const [gmax, setGmax] = useState<number | "">(r.grade_max ?? "");
  const [std, setStd] = useState(r.standards.map((s) => s.id));
  const [tags, setTags] = useState(r.cross_tags.map((c) => c.code));
  const [visible, setVisible] = useState(r.pupil_visible);
  const [note, setNote] = useState("");
  const [nextUrl, setNextUrl] = useState("");
  const [nextBody, setNextBody] = useState("");
  const [file, setFile] = useState<File | null>(null);
  useEffect(() => { libraryStudioApi.resource(r.id).then((x) => setVersions(x.versions), () => setVersions([])); }, [r.id, r.latest_version]);
  const openVersion = (v?: number) => libraryStudioApi.open(r.id, v).then(setContent, onError);
  const sel = "min-h-11 rounded-sm border border-border bg-surface-1 px-3";
  return (
    <div className="mt-3 flex flex-col gap-4 border-t border-border pt-3">
      <div className="flex flex-wrap gap-2">
        <Btn tone="outline" onClick={() => openVersion()}>{t("b2.library.open")}</Btn>
        <label className="flex items-center gap-2"><span className="text-sm">{t("b2.library.moveTo")}</span>
          <select className={sel} value="" onChange={(e) => { if (e.target.value) void act(() => libraryStudioApi.move(r.id, e.target.value), t("b2.library.moved")); }}>
            <option value="">{t("b1.overview.choose")}</option>
            {folders.filter((f) => f.id !== r.folder_id).map((f) => <option key={f.id} value={f.id}>{t(`b2.library.scope.${f.scope}`)}: {f.name}</option>)}
          </select>
        </label>
        <Btn tone="danger" onClick={() => act(() => libraryStudioApi.archive(r.id), t("b2.library.archived"))}>{t("b2.studio.archive")}</Btn>
      </div>
      {content && <ContentPreview content={content} />}

      <form className="flex flex-col gap-3" onSubmit={(e) => {
        e.preventDefault();
        void act(async () => libraryApi.setDetails(r.id, {
          title, language: r.language, description: description || null, subject: subject || null,
          grade_min: gmin === "" ? null : gmin, grade_max: gmax === "" ? null : gmax, standard_ids: std,
          cross_tags: tags, pupil_visible: visible }), t("b2.saved"));
      }}>
        <h3 className="font-semibold text-heading">{t("b2.library.details")}</h3>
        <Field label={t("b2.resources.linkTitle")} required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
        <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.library.description")}</span>
          <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} className="rounded-sm border border-border bg-background p-3" />
        </label>
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t("b2.studio.subject")}</span>
            <select className={sel} value={subject} onChange={(e) => { setSubject(e.target.value); setStd([]); }}>
              <option value="">{t("b2.library.any")}</option>
              {LESSON_SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${camelKey(s)}`)}</option>)}
            </select>
          </label>
          {(["min", "max"] as const).map((k) => (
            <label key={k} className="flex flex-col gap-1.5"><span className="text-sm font-medium text-heading">{t(k === "min" ? "b2.library.gradeMin" : "b2.library.gradeMax")}</span>
              <select className={sel} value={k === "min" ? gmin : gmax} onChange={(e) => (k === "min" ? setGmin : setGmax)(e.target.value === "" ? "" : Number(e.target.value))}>
                <option value="">{t("b2.library.any")}</option>
                {Array.from({ length: 13 }, (_, g) => <option key={g} value={g}>{g === 0 ? t("b2.studio.kg") : g}</option>)}
              </select>
            </label>
          ))}
          <label className="flex min-h-11 items-center gap-2">
            <input type="checkbox" className="size-5" checked={visible} onChange={(e) => setVisible(e.target.checked)} />
            {t("b2.library.pupilsMaySee")}
          </label>
        </div>
        {subject && gmin !== "" && <StandardsPicker org={org} subject={subject} grade={gmin} chosen={std} onChange={setStd} max={20} />}
        <TagPicker chosen={tags} onChange={setTags} />
        <Btn type="submit" className="w-fit">{t("b2.studio.save")}</Btn>
      </form>

      <div className="flex flex-col gap-3">
        <h3 className="font-semibold text-heading">{t("b2.library.versions")}</h3>
        <ul className="text-sm">
          {versions.map((v) => (
            <li key={v.number} className="flex flex-wrap items-center gap-2">
              <button type="button" className="min-h-11 underline" onClick={() => openVersion(v.number)}>v{v.number}</button>
              <span className="text-muted-foreground">{v.created_at ? when(v.created_at, locale) : ""}{v.file_name ? ` · ${v.file_name}` : ""}{v.note ? ` · ${v.note}` : ""}</span>
            </li>
          ))}
        </ul>
        <form className="flex flex-col gap-2" onSubmit={(e) => {
          e.preventDefault();
          void act(async () => {
            if (r.kind === "file") { if (file) await libraryStudioApi.uploadVersion(r.id, file, note); }
            else await libraryStudioApi.addVersion(r.id, { note: note || undefined, url: r.kind === "link" ? nextUrl : undefined, body: r.kind === "text" ? nextBody : undefined });
            setNote(""); setNextUrl(""); setNextBody(""); setFile(null);
          }, t("b2.library.versionAdded"));
        }}>
          {r.kind === "link" && <Field label={t("b2.resources.linkUrl")} type="url" required dir="ltr" value={nextUrl} onChange={(e) => setNextUrl(e.target.value)} />}
          {r.kind === "text" && <textarea aria-label={t("b2.library.textBody")} required rows={4} value={nextBody} onChange={(e) => setNextBody(e.target.value)} className="rounded-sm border border-border bg-background p-3" />}
          {r.kind === "file" && <input aria-label={t("b2.library.chooseFile")} type="file" required onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="min-h-11 w-full max-w-full" />}
          <Field label={t("b2.library.versionNote")} maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} />
          <Btn type="submit" tone="outline" className="w-fit">{t("b2.library.addVersion")}</Btn>
        </form>
      </div>
    </div>
  );
}

function ContentPreview({ content }: { content: Content }) {
  const t = useT();
  if (content.kind === "text") return <pre className="whitespace-pre-wrap rounded-md bg-surface-2 p-3 text-sm">{content.body}</pre>;
  const href = safeHref(content.url);
  if (!href) return null;
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center underline">
      {content.kind === "file" ? t("b2.pupil.openFile", { name: content.file_name }) : t("b2.pupil.openLink")} (v{content.version})
    </a>
  );
}
