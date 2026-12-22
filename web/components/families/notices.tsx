"use client";
// School notices (B5) as a reader sees them, and the form staff publish them with.

import { useState } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { Select, TextArea, Tick, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError, newKey } from "@/lib/api";
import { noticesApi, noticeText, type Audience, type Notice } from "@/lib/family";
import type { SchoolClass } from "@/lib/schools";

/** Notices for a parent (about one child) or a pupil. Opening one tells the school it was read. */
export function NoticeList({ notices, pupil, act }: { notices: Notice[]; pupil: string | null; act: (a: () => Promise<unknown>) => Promise<boolean> }) {
  const t = useT();
  const locale = useLocale();
  const when = useWhen();
  if (notices.length === 0) return <p className="text-muted-foreground">{t("b5.notices.none")}</p>;
  return (
    <ul className="flex flex-col gap-3">
      {notices.map((n) => {
        const text = noticeText(n, locale);
        return (
          <li key={n.id}>
            <details className="rounded-lg bg-card p-5" onToggle={(e) => { if (e.currentTarget.open && !n.read) void act(() => noticesApi.open(n.id, false, pupil)); }}>
              <summary className="min-h-11 cursor-pointer">
                <span lang={text.lang} dir="auto" className={n.read ? "" : "font-semibold text-heading"}>{text.title}</span>
                <span className="mt-1 flex flex-wrap gap-2 text-sm text-muted-foreground">
                  <span>{when(n.published_at)}</span>
                  {!n.read && <span className="rounded-full bg-primary px-2 text-primary-foreground">{t("b5.notices.new")}</span>}
                  {n.urgent && <span className="rounded-full border border-danger px-2 text-danger">{t("b5.notices.urgent")}</span>}
                  {n.needs_ack && !n.acknowledged && <span className="rounded-full border border-border px-2">{t("b5.notices.waiting")}</span>}
                </span>
              </summary>
              <p lang={text.lang} dir="auto" className="mt-3 whitespace-pre-line text-heading">{text.body}</p>
              {n.needs_ack && (n.acknowledged ? <p className="mt-3 text-sm">{t("b5.notices.acknowledged")}</p> : (
                <Button className="mt-4" onClick={() => act(() => noticesApi.open(n.id, true, pupil))}>{t("b5.notices.acknowledge")}</Button>
              ))}
            </details>
          </li>
        );
      })}
    </ul>
  );
}

const AUDIENCES: Audience[] = ["families", "parents", "pupils", "staff"];

export function NoticeForm({ org, classes, leads, onDone }: { org: string; classes: SchoolClass[]; leads: boolean; onDone: () => Promise<void> }) {
  const t = useT();
  const empty = { cls: leads ? "" : classes[0]?.id ?? "", audience: "families" as Audience, title_ar: "", body_ar: "", title_en: "", body_en: "", needs_ack: false, urgent: false };
  const [f, setF] = useState(empty);
  const [key, setKey] = useState(() => newKey("notice"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const set = (p: Partial<typeof empty>) => { setDone(false); setF((o) => ({ ...o, ...p })); };
  const half = (a: string, b: string) => !a.trim() !== !b.trim();
  const ready = (f.title_ar.trim() || f.title_en.trim()) && !half(f.title_ar, f.body_ar) && !half(f.title_en, f.body_en);

  async function publish() {
    setBusy(true); setError(null);
    try {
      const v = (s: string) => s.trim() || null;
      await noticesApi.publish({
        organisation_id: org, class_id: f.cls || null, audience: f.audience, needs_ack: f.needs_ack, urgent: f.urgent,
        title_ar: v(f.title_ar), body_ar: v(f.body_ar), title_en: v(f.title_en), body_en: v(f.body_en),
      }, key);
      setF(empty); setKey(newKey("notice")); setDone(true);
      await onDone();
    } catch (e) { setError(e instanceof ApiError ? e.message : t("screens.saveFailed")); }
    finally { setBusy(false); }
  }

  return (
    <Card>
      <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void publish(); }}>
        <h2 className="text-xl font-semibold text-heading">{t("b5.notices.write")}</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <Select label={t("b5.notices.where")} value={f.cls} onChange={(e) => set({ cls: e.target.value, audience: e.target.value && f.audience === "staff" ? "families" : f.audience, urgent: f.urgent })}>
            {leads && <option value="">{t("b5.notices.wholeSchool")}</option>}
            {classes.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </Select>
          <Select label={t("b5.notices.who")} value={f.audience} onChange={(e) => set({ audience: e.target.value as Audience })}>
            {AUDIENCES.filter((a) => a !== "staff" || !f.cls).map((a) => <option key={a} value={a}>{t(`b5.audience.${a}`)}</option>)}
          </Select>
        </div>
        <p className="text-sm text-muted-foreground">{t("b5.notices.languages")}</p>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="flex flex-col gap-3">
            <Field label={t("b5.notices.titleAr")} lang="ar" dir="rtl" maxLength={120} value={f.title_ar} onChange={(e) => set({ title_ar: e.target.value })} />
            <TextArea label={t("b5.notices.bodyAr")} lang="ar" dir="rtl" rows={5} maxLength={4000} value={f.body_ar} onChange={(e) => set({ body_ar: e.target.value })} />
          </div>
          <div className="flex flex-col gap-3">
            <Field label={t("b5.notices.titleEn")} lang="en" dir="ltr" maxLength={120} value={f.title_en} onChange={(e) => set({ title_en: e.target.value })} />
            <TextArea label={t("b5.notices.bodyEn")} lang="en" dir="ltr" rows={5} maxLength={4000} value={f.body_en} onChange={(e) => set({ body_en: e.target.value })} />
          </div>
        </div>
        <Tick label={t("b5.notices.needsAck")} checked={f.needs_ack} onChange={(v) => set({ needs_ack: v })} />
        {leads && <Tick label={t("b5.notices.urgentTick")} checked={f.urgent} onChange={(v) => set({ urgent: v })} />}
        <ErrorNote message={error} />
        {done && <p role="status">{t("b5.notices.published")}</p>}
        <Button type="submit" className="w-fit" disabled={busy || !ready}>{t("b5.notices.publish")}</Button>
      </form>
    </Card>
  );
}
