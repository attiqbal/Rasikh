"use client";
// The learning portfolio (B5): what a family sees, what staff and pupils add, and the teacher's
// review of what a pupil added. Photos, audio and video need a parent's agreement first.

import { useState } from "react";
import { Button, Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, TextArea, Tick, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError, newKey } from "@/lib/api";
import { PORTFOLIO_AREAS, PORTFOLIO_KINDS, portfolioApi, type PortfolioItem } from "@/lib/family";
import { camel } from "@/lib/rasikh";

type Act = (a: () => Promise<unknown>) => Promise<boolean>;
const ACCEPT: Record<string, string> = {
  photo: "image/jpeg,image/png,image/webp,image/heic", audio: "audio/*", video: "video/mp4,video/webm,video/quicktime", document: "application/pdf,image/jpeg,image/png",
};
const MEDIA = ["photo", "audio", "video"];

export function PortfolioItems({ items, view, act, names }: { items: PortfolioItem[]; view: "family" | "staff" | "pupil"; act: Act; names?: Map<string, string> }) {
  const t = useT();
  if (items.length === 0) return <p className="text-muted-foreground">{t("b5.portfolio.none")}</p>;
  return <ul className="grid gap-4 md:grid-cols-2">{items.map((i) => <li key={i.id}><ItemCard i={i} view={view} act={act} name={i.pupil_id && names?.get(i.pupil_id)} /></li>)}</ul>;
}

function ItemCard({ i, view, act, name }: { i: PortfolioItem; view: "family" | "staff" | "pupil"; act: Act; name?: string }) {
  const t = useT();
  const when = useWhen();
  const [comment, setComment] = useState(i.teacher_comment ?? "");
  const kind = t(`b5.portfolio.kinds.${i.kind}`);
  return (
    <Card className="h-full">
      {name && <h3 className="mb-1 font-semibold text-heading">{name}</h3>}
      <p className="text-sm text-muted-foreground">{[kind, t(`b5.portfolio.areas.${camel(i.area)}`), when(i.created_at), t(`b5.portfolio.by.${i.added_by}`)].join(" · ")}</p>
      {i.file_url && (i.kind === "photo" ? (
        // The address is signed and short-lived, so the image optimiser cannot fetch it.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={i.file_url} alt={i.caption ?? kind} className="mt-3 max-h-80 w-full rounded-md object-contain" />
      ) : i.kind === "audio" ? <audio controls src={i.file_url} className="mt-3 w-full" />
        : i.kind === "video" ? <video controls src={i.file_url} className="mt-3 w-full rounded-md" />
        : <a href={i.file_url} className="mt-3 inline-flex min-h-11 items-center underline">{t("b5.portfolio.openFile")}</a>)}
      {i.caption && <p dir="auto" lang={i.caption_language ?? undefined} className="mt-3 whitespace-pre-line text-heading">{i.caption}</p>}
      {i.waiting && <p className="mt-2 text-sm">{t("b5.portfolio.waiting")}</p>}
      {i.teacher_comment && view !== "staff" && <p dir="auto" className="mt-3 border-s-2 border-primary ps-3">{t("b5.portfolio.teacherSays", { text: i.teacher_comment })}</p>}
      {i.family_notes.map((n, k) => <p key={k} dir="auto" className="mt-3 border-s-2 border-border ps-3">{t("b5.portfolio.familySays", { text: n.body })}</p>)}
      {view === "family" && <FamilyNote item={i.id} act={act} />}
      {view === "staff" && (
        <div className="mt-3 flex flex-col gap-3">
          <p className="text-sm">{t(`b5.portfolio.status.${i.status ?? "published"}`)}{i.share_with_family === false && ` · ${t("b5.portfolio.notShared")}`}</p>
          <TextArea label={t("b5.portfolio.comment")} rows={2} maxLength={500} value={comment} onChange={(e) => setComment(e.target.value)} />
          <div className="flex flex-wrap gap-2">
            <Btn onClick={() => act(() => portfolioApi.review(i.id, true, comment.trim() || null))}>{t(i.status === "published" ? "b5.portfolio.saveComment" : "b5.portfolio.publish")}</Btn>
            {i.status !== "hidden" && <Btn tone="danger" onClick={() => act(() => portfolioApi.review(i.id, false, comment.trim() || null))}>{t("b5.portfolio.hide")}</Btn>}
          </div>
        </div>
      )}
    </Card>
  );
}

function FamilyNote({ item, act }: { item: string; act: Act }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [key] = useState(() => newKey("fnote"));
  if (!open) return <button type="button" className="mt-2 min-h-11 underline" onClick={() => setOpen(true)}>{t("b5.portfolio.addNote")}</button>;
  return (
    <form className="mt-3 flex flex-col gap-2" onSubmit={async (e) => { e.preventDefault(); if (await act(() => portfolioApi.note(item, text, key))) setOpen(false); }}>
      <TextArea label={t("b5.portfolio.noteLabel")} rows={2} maxLength={300} value={text} onChange={(e) => setText(e.target.value)} />
      <Btn type="submit" className="w-fit" disabled={!text.trim()}>{t("b5.portfolio.saveNote")}</Btn>
    </form>
  );
}

/** `pupil` null: the pupil adds their own work, which waits for the teacher. */
export function AddToPortfolio({ cls, pupil, mediaAllowed, onDone }: { cls: string; pupil: string | null; mediaAllowed: boolean; onDone: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const kinds = PORTFOLIO_KINDS.filter((k) => mediaAllowed || !MEDIA.includes(k));
  const [kind, setKind] = useState<string>("note");
  const [area, setArea] = useState<string>("learning");
  const [caption, setCaption] = useState("");
  const [lang, setLang] = useState<"ar" | "en">(locale === "ar" ? "ar" : "en");
  const [share, setShare] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [key, setKey] = useState(() => newKey("pf"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  async function add() {
    setBusy(true); setError(null); setDone(false);
    try {
      const id = kind !== "note" && file ? (await portfolioApi.upload(cls, pupil, kind, file)).file_id : null;
      await portfolioApi.add(cls, pupil, { kind, area, file_id: id, caption: caption.trim() || null, caption_language: caption.trim() ? lang : null, share_with_family: share }, key);
      setCaption(""); setFile(null); setKey(newKey("pf")); setDone(true);
      await onDone();
    } catch (e) { setError(e instanceof ApiError ? e.message : t("screens.saveFailed")); }
    setBusy(false);
  }
  return (
    <Card>
      <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void add(); }}>
        <h2 className="text-xl font-semibold text-heading">{t(pupil ? "b5.portfolio.add" : "b5.portfolio.addMine")}</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          <Select label={t("b5.portfolio.kind")} value={kind} onChange={(e) => { setKind(e.target.value); setFile(null); }}>
            {kinds.map((k) => <option key={k} value={k}>{t(`b5.portfolio.kinds.${k}`)}</option>)}
          </Select>
          <Select label={t("b5.portfolio.area")} value={area} onChange={(e) => setArea(e.target.value)}>
            {PORTFOLIO_AREAS.map((a) => <option key={a} value={a}>{t(`b5.portfolio.areas.${camel(a)}`)}</option>)}
          </Select>
          <Select label={t("b5.portfolio.language")} value={lang} onChange={(e) => setLang(e.target.value as "ar" | "en")}>
            <option value="ar">{t("screens.arabic")}</option><option value="en">{t("screens.english")}</option>
          </Select>
        </div>
        {!mediaAllowed && <p className="text-sm text-muted-foreground">{t("b5.portfolio.noConsent")}</p>}
        {kind !== "note" && (
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("b5.portfolio.file")}</span>
            <input key={key + kind} type="file" accept={ACCEPT[kind]} onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="block min-h-11 w-full max-w-full" />
          </label>
        )}
        <TextArea label={t(kind === "note" ? "b5.portfolio.note" : "b5.portfolio.caption")} maxLength={500} value={caption} onChange={(e) => setCaption(e.target.value)} />
        {pupil && <Tick label={t("b5.portfolio.share")} checked={share} onChange={setShare} />}
        <ErrorNote message={error} />
        {done && <p role="status">{t(pupil ? "b5.portfolio.added" : "b5.portfolio.addedMine")}</p>}
        <Button type="submit" className="w-fit" disabled={busy || (kind === "note" ? !caption.trim() : !file)}>{t("b5.portfolio.addButton")}</Button>
      </form>
    </Card>
  );
}
