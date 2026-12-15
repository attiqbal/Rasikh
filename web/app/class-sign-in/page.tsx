"use client";

// B4 part 2: the classroom sign-in screen for the youngest pupils. Only on a device a teacher set
// up for the class: tap your name, then your three pictures (or show your card, if the school
// uses cards). Large targets, no reading needed beyond your own name.

import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, QrCode } from "lucide-react";
import { ApiError, csrf, get, post } from "@/lib/api";
import { Btn, IconBtn, LiveStatus, Sheet, Surface } from "@/components/ui/primitives";
import { Shell } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Picture, PICTURE_IDS } from "@/components/b4/pictures";

type View = { class_name: string; grade: number; qr: boolean; pupils: { id: string; name: string; locked: boolean }[] };
type Detector = { detect: (s: HTMLVideoElement) => Promise<{ rawValue: string }[]> };

function scannerAvailable(): boolean {
  return typeof window !== "undefined" && "BarcodeDetector" in window && !!navigator.mediaDevices;
}

function CardScanner({ onCard, onClose }: { onCard: (card: string) => void; onClose: () => void }) {
  const t = useT();
  const video = useRef<HTMLVideoElement>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const found = useRef(onCard);
  found.current = onCard;
  const blocked = t("b4.class.cameraBlocked");
  useEffect(() => {
    let stream: MediaStream | null = null;
    let stop = false;
    const Ctor = (window as unknown as { BarcodeDetector: new (o: { formats: string[] }) => Detector }).BarcodeDetector;
    const detector = new Ctor({ formats: ["qr_code"] });
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } }).then(async (s) => {
      stream = s;
      if (!video.current) return;
      video.current.srcObject = s;
      await video.current.play();
      while (!stop && video.current) {
        const codes = await detector.detect(video.current).catch(() => []);
        if (codes[0]?.rawValue) { found.current(codes[0].rawValue); return; }
        await new Promise((r) => setTimeout(r, 250));
      }
    }).catch(() => setProblem(blocked));
    return () => { stop = true; stream?.getTracks().forEach((tr) => tr.stop()); };
  }, [blocked]);
  return (
    <Sheet open onClose={onClose} title={t("b4.class.showCard")}>
      {problem ? <p role="alert">{problem}</p> : <video ref={video} muted playsInline className="w-full rounded-[var(--radius-lg)]" />}
    </Sheet>
  );
}

export default function ClassSignIn() {
  const t = useT();
  const locale = useLocale();
  const [view, setView] = useState<View | null>(null);
  const [missing, setMissing] = useState(false);
  const [pupil, setPupil] = useState<View["pupils"][number] | null>(null);
  const [chosen, setChosen] = useState<number[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const [scan, setScan] = useState(false);
  const [canScan, setCanScan] = useState(false);

  useEffect(() => {
    setCanScan(scannerAvailable());
    get<View>("/auth/class-device").then(setView).catch(() => setMissing(true));
  }, []);

  async function done(r: { csrf_token: string }) {
    csrf.set(r.csrf_token);
    window.location.replace("/app");
  }

  async function tap(i: number) {
    if (!pupil || chosen.length >= 3) return;
    const next = [...chosen, i];
    setChosen(next);
    if (next.length < 3) return;
    try {
      await done(await post<{ csrf_token: string }>("/auth/class-device/pictures", { pupil_id: pupil.id, pictures: next }));
    } catch (err) {
      setChosen([]);
      setNote(err instanceof ApiError && err.status === 423 ? t("b4.class.locked") : t("b4.class.tryAgain"));
    }
  }

  async function card(value: string) {
    setScan(false);
    try {
      await done(await post<{ csrf_token: string }>("/auth/class-device/qr", { card: value }));
    } catch {
      setNote(t("b4.class.cardFailed"));
    }
  }

  if (missing) {
    return (
      <Shell title={t("b4.class.title")}>
        <p>{t("b4.class.notSetUp")}</p>
        <a href="/pupil-sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("b4.class.otherWay")}</a>
      </Shell>
    );
  }
  if (!view) return null;
  const Back = locale === "ar" ? ArrowRight : ArrowLeft;

  return (
    <main data-size="large" className="mx-auto flex min-h-dvh max-w-5xl flex-col gap-6 p-6">
      <h1 className="text-3xl font-bold text-heading">{pupil ? t("b4.class.yourPictures", { name: pupil.name }) : view.class_name}</h1>
      <LiveStatus>{note ?? ""}</LiveStatus>
      {note && <p role="alert" className="text-xl font-semibold text-danger">{note}</p>}
      {!pupil && (
        <>
          <p className="text-xl">{t("b4.class.tapName")}</p>
          <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {view.pupils.map((p) => (
              <li key={p.id}>
                <Btn tone="outline" className="min-h-24 w-full text-2xl" disabled={p.locked} onClick={() => { setPupil(p); setChosen([]); setNote(p.locked ? t("b4.class.locked") : null); }}>
                  {p.name}
                </Btn>
              </li>
            ))}
          </ul>
          {view.qr && canScan && (
            <Btn tone="quiet" className="self-start text-xl" onClick={() => setScan(true)}>
              <QrCode aria-hidden className="size-7" />
              {t("b4.class.showCard")}
            </Btn>
          )}
          {view.pupils.length === 0 && <p>{t("b4.class.noneReady")}</p>}
        </>
      )}
      {pupil && (
        <>
          <div className="flex items-center gap-4">
            <IconBtn label={t("b4.class.notMe")} onClick={() => { setPupil(null); setChosen([]); setNote(null); }}>
              <Back aria-hidden className="size-7" />
            </IconBtn>
            <ol aria-label={t("b4.class.chosen", { n: chosen.length })} className="flex gap-3">
              {[0, 1, 2].map((slot) => (
                <li key={slot} className="grid size-16 place-items-center rounded-full border-2 border-border text-4xl">
                  {chosen[slot] !== undefined ? <Picture index={chosen[slot]} /> : null}
                </li>
              ))}
            </ol>
          </div>
          <Surface className="grid grid-cols-3 gap-4 p-4 sm:grid-cols-4">
            {PICTURE_IDS.map((id, i) => (
              <button
                key={id}
                type="button"
                onClick={() => tap(i)}
                className="target grid aspect-square place-items-center rounded-[var(--radius-lg)] bg-surface-3 text-6xl ease-motion transition-transform active:scale-95"
              >
                <Picture index={i} />
              </button>
            ))}
          </Surface>
        </>
      )}
      {scan && <CardScanner onCard={card} onClose={() => setScan(false)} />}
    </main>
  );
}
