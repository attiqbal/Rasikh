"use client";

// B4 part 2: a teacher sets up picture sign-in for a KG to Grade 2 class. Make this browser the
// class's sign-in device, print each pupil's card (name, three pictures, QR if the school uses
// cards), and give new pictures to a pupil who forgot them or got locked out.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Printer, Tablet } from "lucide-react";
import { ApiError, api, get, post } from "@/lib/api";
import { qrPath } from "@/lib/qr";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Picture } from "@/components/b4/pictures";

type Overview = {
  pupils: { pupil_id: string; name: string; pictures: boolean; locked: boolean; qr_card: boolean }[];
  devices: { id: string; label: string; expires_at: string; last_used_at: string | null }[];
};
type CardOut = { pupil_id: string; name: string; pictures: number[]; qr: string | null };

function Qr({ value, label }: { value: string; label: string }) {
  const { size, d } = qrPath(value);
  return (
    <svg role="img" aria-label={label} viewBox={`0 0 ${size} ${size}`} className="size-32 bg-white" shapeRendering="crispEdges">
      <path d={d} fill="#000" />
    </svg>
  );
}

export default function ClassSignInSetup({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const [data, setData] = useState<Overview | null>(null);
  const [cards, setCards] = useState<CardOut[]>([]);
  const [label, setLabel] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  useTabTitle(t("b4.class.setupTitle"));

  const load = useCallback(() => get<Overview>(`/schools/classes/${id}/picture-sign-in`).then(setData)
    .catch((e) => setError(e instanceof ApiError && e.status === 404 ? t("school.classNotFound") : t("school.loadFailed"))), [id, t]);
  useEffect(() => { void load(); }, [load]);

  async function run(fn: () => Promise<void>) {
    setError(null);
    try { await fn(); await load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("school.saveFailed")); }
  }
  const issue = (pupil_ids: string[] | null) => run(async () => {
    const r = await post<{ cards: CardOut[] }>(`/schools/classes/${id}/picture-sign-in/cards`, { pupil_ids });
    setCards(r.cards);
    setStatus(t("b4.class.cardsReady", { n: r.cards.length }));
  });
  const day = (iso: string) => new Date(iso).toLocaleDateString(locale === "ar" ? "ar-QA" : "en-GB");

  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const without = data.pupils.filter((p) => !p.pictures).length;

  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline print:hidden">{t("b4.class.backToClass")}</Link>
      <h1 className="text-3xl font-bold text-heading print:hidden">{t("b4.class.setupTitle")}</h1>
      <p className="max-w-prose text-muted-foreground print:hidden">{t("b4.class.setupBody")}</p>
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>

      <Surface className="flex flex-col gap-4 p-5 print:hidden">
        <h2 className="text-xl font-semibold text-heading">{t("b4.class.devicesTitle")}</h2>
        {data.devices.length === 0 && <p className="text-sm text-muted-foreground">{t("b4.class.noDevices")}</p>}
        <ul className="flex flex-col gap-2">
          {data.devices.map((d) => (
            <li key={d.id} className="flex flex-wrap items-center justify-between gap-3">
              <span>
                <span className="font-medium text-heading">{d.label}</span>{" "}
                <span className="text-sm text-muted-foreground">{t("b4.class.deviceUntil", { date: day(d.expires_at) })}</span>
              </span>
              <Btn tone="danger" onClick={() => run(async () => { await api("DELETE", `/schools/classes/${id}/picture-sign-in/devices/${d.id}`); })}>{t("b4.removeItem")}</Btn>
            </li>
          ))}
        </ul>
        <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); void run(async () => { await post(`/schools/classes/${id}/picture-sign-in/device`, { label }); setStatus(t("b4.class.deviceDone")); window.location.href = "/class-sign-in"; }); }}>
          <Field label={t("b4.class.deviceLabel")} maxLength={60} value={label} onChange={(e) => setLabel(e.target.value)} />
          <p className="text-sm text-muted-foreground">{t("b4.class.deviceHint")}</p>
          <Btn type="submit" className="self-start"><Tablet aria-hidden className="size-5" />{t("b4.class.makeDevice")}</Btn>
        </form>
      </Surface>

      <Surface className="flex flex-col gap-4 p-5 print:hidden">
        <h2 className="text-xl font-semibold text-heading">{t("b4.class.pupilsTitle")}</h2>
        {without > 0 && <Btn className="self-start" onClick={() => issue(null)}>{t("b4.class.issueAll", { n: without })}</Btn>}
        <ul className="flex flex-col gap-2">
          {data.pupils.map((p) => (
            <li key={p.pupil_id} className="flex flex-wrap items-center justify-between gap-3">
              <span>
                <span className="font-medium text-heading">{p.name}</span>{" "}
                <span className="text-sm text-muted-foreground">
                  {p.locked ? t("b4.class.isLocked") : p.pictures ? t("b4.class.hasPictures") : t("b4.class.noPictures")}
                </span>
              </span>
              <Btn tone="outline" onClick={() => issue([p.pupil_id])}>{p.pictures ? t("b4.class.newPictures") : t("b4.class.givePictures")}</Btn>
            </li>
          ))}
        </ul>
      </Surface>

      {cards.length > 0 && (
        <section aria-labelledby="b4-cards" className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-3 print:hidden">
            <h2 id="b4-cards" className="text-xl font-semibold text-heading">{t("b4.class.cardsTitle")}</h2>
            <Btn tone="outline" onClick={() => window.print()}><Printer aria-hidden className="size-5" />{t("b4.print")}</Btn>
          </div>
          <p className="text-sm text-muted-foreground print:hidden">{t("b4.class.cardsOnce")}</p>
          <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 print:grid-cols-2">
            {cards.map((c) => (
              <li key={c.pupil_id} className="flex items-center justify-between gap-4 rounded-[var(--radius-lg)] border-2 border-dashed border-border p-4 break-inside-avoid">
                <div className="flex flex-col gap-3">
                  <span className="text-2xl font-bold">{c.name}</span>
                  <span className="flex gap-3 text-5xl">{c.pictures.map((i, n) => <Picture key={n} index={i} />)}</span>
                </div>
                {c.qr && <Qr value={c.qr} label={t("b4.class.qrLabel", { name: c.name })} />}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
