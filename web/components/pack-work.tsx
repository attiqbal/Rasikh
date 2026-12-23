"use client";

// Paper pages from a lesson pack (Rasikh B8): the pupil, or a parent for them, sends a photo of
// each finished page, and the class teacher opens them. Work for the teacher to read, not a mark.

import { useState } from "react";
import { ErrorNote } from "@/components/ui";
import { useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { continuityApi, type PackPage } from "@/lib/continuity";
import { shrinkPhoto } from "@/lib/photo";
import { schoolsApi } from "@/lib/schools";

const pageNumber = (key: string) => Number(/^photo-(\d+)$/.exec(key)?.[1] ?? 0);

function Pages({ pages }: { pages: PackPage[] }) {
  const t = useT();
  const when = useWhen();
  return (
    <ul className="flex flex-col">
      {[...pages].sort((a, b) => pageNumber(a.item_key) - pageNumber(b.item_key)).map((p, i) => (
        <li key={p.item_key}>
          <a href={p.url} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center underline">{t("packWork.page", { n: pageNumber(p.item_key) || i + 1 })}</a>{" "}
          <span className="text-sm text-muted-foreground">{when(p.synced_at, true)}</span>
        </li>
      ))}
    </ul>
  );
}

export function SendPages({ pack, pupil }: { pack: string; pupil?: string }) {
  const t = useT();
  const [pages, setPages] = useState<PackPage[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(0);
  const mine = async () => {
    const id = pupil ?? (await schoolsApi.me()).pupil?.id;
    return id ? continuityApi.work(pack, id) : [];
  };
  async function send(files: File[]) {
    if (!files.length) return;
    setBusy(true); setError(null); setSent(0);
    try {
      const have = await mine();
      let n = Math.max(0, ...have.map((p) => pageNumber(p.item_key)));
      for (const f of files) {
        const data_base64 = await shrinkPhoto(f);
        await continuityApi.sendWork(pack, [{ item_key: `photo-${++n}`, base_version: 0, data_base64, work_format: "photo", content_type: "image/jpeg", client_saved_at: new Date().toISOString() }], pupil);
        setSent((x) => x + 1);
      }
      setPages(await mine());
    } catch { setError(t("packWork.failed")); } finally { setBusy(false); }
  }
  return (
    <div className="mb-3 flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-x-5">
        <label className="inline-flex min-h-11 cursor-pointer items-center rounded-full border border-border px-4 font-medium focus-within:ring-2">
          {busy ? t("packWork.sending") : t(pupil ? "packWork.sendChild" : "packWork.send")}
          <input type="file" accept="image/*" multiple disabled={busy} className="sr-only" onChange={(e) => { const files = Array.from(e.target.files ?? []); e.target.value = ""; void send(files); }} />
        </label>
        {!pages && <button type="button" className="min-h-11 underline" onClick={() => mine().then(setPages, () => setError(t("packWork.failed")))}>{t("packWork.seeMine")}</button>}
      </div>
      {sent > 0 && !busy && <p role="status">{t("packWork.sent", { n: sent })}</p>}
      <ErrorNote message={error} />
      {pages && (pages.length ? <Pages pages={pages} /> : <p className="text-sm text-muted-foreground">{t("packWork.none")}</p>)}
    </div>
  );
}

/** For the class teacher. Opening a pupil's pages is recorded for the family's privacy page. */
export function ClassPages({ pack, pupils }: { pack: string; pupils: { id: string; display_name: string }[] }) {
  const t = useT();
  const [pupil, setPupil] = useState("");
  const [pages, setPages] = useState<PackPage[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  function choose(id: string) {
    setPupil(id); setPages(null); setError(null);
    if (id) continuityApi.work(pack, id).then(setPages, () => setError(t("packWork.failed")));
  }
  return (
    <div className="mb-3">
      <label className="flex w-fit max-w-full flex-wrap items-center gap-2 text-sm">
        <span>{t("packWork.whose")}</span>
        <select value={pupil} onChange={(e) => choose(e.target.value)} className="min-h-11 max-w-full rounded-sm border border-border bg-background px-3">
          <option value="">{t("packWork.choose")}</option>
          {pupils.map((p) => <option key={p.id} value={p.id}>{p.display_name}</option>)}
        </select>
      </label>
      <ErrorNote message={error} />
      {pages && (pages.length ? <Pages pages={pages} /> : <p className="text-sm text-muted-foreground">{t("packWork.none")}</p>)}
    </div>
  );
}
