"use client";

// A class's families (B5, WS3): which parents are linked to each pupil, how many families the
// weekly message reached, and writing to a parent. School admins add and remove links.

import { use, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { Btn, Sheet } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { NewThread } from "@/components/families/threads";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { familyApi, linksApi, type ParentLink } from "@/lib/family";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function ClassFamilies({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const router = useRouter();
  const { data, error, act, reload } = useLoad(async () => {
    const [klass, links, reach] = await Promise.all([schoolsApi.klass(id), linksApi.forClass(id), familyApi.reach(id).catch(() => null)]);
    return { klass, links: links.links, reach };
  }, [id]);
  const [writing, setWriting] = useState<{ pupil: string; name: string; people: ParentLink[] } | null>(null);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.families.title")} intro={t("b5.families.intro")} />
      <ErrorNote message={error} />
      <nav aria-label={t("b5.families.title")} className="flex flex-wrap gap-x-5">
        <Link className="inline-flex min-h-11 items-center underline" href={`/app/school/class/${id}/weekly`}>{t("b5.weekly.open")}</Link>
        <Link className="inline-flex min-h-11 items-center underline" href={`/app/school/class/${id}/portfolio`}>{t("b5.portfolio.title")}</Link>
        {data && <Link className="inline-flex min-h-11 items-center underline" href={`/app/school/notices/${data.klass.organisation_id}`}>{t("b5.notices.title")}</Link>}
        <Link className="inline-flex min-h-11 items-center underline" href="/app/messages">{t("b5.threads.title")}</Link>
      </nav>
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.reach && (
            <Card>
              <h2 className="mb-1 font-semibold text-heading">{t("b5.families.reachTitle")}</h2>
              <p>{t("b5.families.reach", { reached: data.reach.families_reached, linked: data.reach.families_linked, pupils: data.reach.pupils })}</p>
            </Card>
          )}
          <Card>
            <h2 className="mb-3 text-xl font-semibold text-heading">{t("b5.families.linked")}</h2>
            {data.klass.can_manage && <p className="mb-3 text-sm text-muted-foreground">{t("b5.families.howTo")}</p>}
            {data.klass.pupils.length === 0 && <p className="text-muted-foreground">{t("school.noPupils")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {data.klass.pupils.map((p) => {
                const mine = data.links.filter((l) => l.pupil_id === p.id);
                return (
                  <li key={p.id} className="flex flex-col gap-2 py-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="font-semibold text-heading">{p.display_name}</h3>
                      {mine.length > 0 && <Btn tone="outline" onClick={() => setWriting({ pupil: p.id, name: p.display_name, people: mine })}>{t("b5.families.write")}</Btn>}
                    </div>
                    {mine.length === 0 && <p className="text-sm text-muted-foreground">{t("b5.families.noParent")}</p>}
                    <ul>
                      {mine.map((l) => (
                        <li key={l.id} className="flex flex-wrap items-center justify-between gap-x-3">
                          <span dir="ltr" className="break-all">{l.email}</span>
                          {data.klass.can_manage && <button type="button" className="min-h-11 text-sm underline" aria-label={t("b5.families.removeOne", { email: l.email, name: p.display_name })} onClick={() => act(() => linksApi.remove(data.klass.organisation_id, l.id))}>{t("school.remove")}</button>}
                        </li>
                      ))}
                    </ul>
                    {data.klass.can_manage && <AddParent name={p.display_name} onAdd={async (email) => { await linksApi.add(data.klass.organisation_id, email, p.id); await reload(); }} />}
                  </li>
                );
              })}
            </ul>
          </Card>
        </>
      )}
      <Sheet open={writing !== null} onClose={() => setWriting(null)} title={t("b5.families.writeAbout", { name: writing?.name ?? "" })}>
        {writing && <NewThread pupil={writing.pupil} people={writing.people.map((l) => ({ id: l.parent_id, label: l.email }))} onStarted={(th) => router.push(`/app/messages/${th.id}`)} />}
      </Sheet>
    </div>
  );
}

function AddParent({ name, onAdd }: { name: string; onAdd: (email: string) => Promise<void> }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try { await onAdd(email); setEmail(""); setOpen(false); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("screens.saveFailed")); }
  }
  if (!open) return <button type="button" className="min-h-11 w-fit text-sm underline" aria-label={t("b5.families.addFor", { name })} onClick={() => setOpen(true)}>{t("b5.families.add")}</button>;
  return (
    <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
      <div className="min-w-48 flex-1"><Field label={t("b5.families.email", { name })} type="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} /></div>
      <Button type="submit" disabled={!email}>{t("b5.families.link")}</Button>
      <Btn tone="quiet" onClick={() => setOpen(false)}>{t("screens.cancel")}</Btn>
      <div className="w-full"><ErrorNote message={error} /></div>
    </form>
  );
}
