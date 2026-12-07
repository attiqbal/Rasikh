"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { createPortal } from "react-dom";
import { Download, Share, SquarePlus, X } from "lucide-react";
import { LogoMark } from "@/components/logo";
import { isStandalone, platformOf, type Platform } from "@/lib/pwa";
import type { T } from "@/lib/i18n";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";
import { SITE_NAME } from "@/lib/site";

// Installable app (PWA), docs/product/PWA.md.
//  - PwaSetup (root layout) registers the service worker (public/sw.js) and keeps Chrome's
//    install offer (beforeinstallprompt) for later, so nothing pops up uninvited.
//  - InstallMenuItem sits in the account menu. On Android and desktop Chrome or Edge it opens the
//    browser's own install dialog; on iPhone and iPad, where Safari has no install button for
//    sites, it shows the three "Add to Home Screen" steps instead. Hidden once installed.

type InstallEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: "accepted" | "dismissed" }> };

let offer: InstallEvent | null = null;
let installed = false;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach((l) => l());
const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => listeners.delete(l);
};

function useInstallState() {
  const canPrompt = useSyncExternalStore(subscribe, () => offer !== null, () => false);
  const done = useSyncExternalStore(subscribe, () => installed || isStandalone(), () => true);
  return { canPrompt, done };
}

export function PwaSetup() {
  useEffect(() => {
    const keep = (e: Event) => {
      e.preventDefault(); // no mini-infobar: the student installs from the account menu when they choose
      offer = e as InstallEvent;
      notify();
    };
    const gone = () => {
      offer = null;
      installed = true;
      notify();
    };
    window.addEventListener("beforeinstallprompt", keep);
    window.addEventListener("appinstalled", gone);

    // Development servers rebuild files under the same names, so the worker only runs in a
    // production build (or when a developer turns it on to test it).
    const enabled = process.env.NODE_ENV === "production" || process.env.NEXT_PUBLIC_EXAMUTOR_SW === "1";
    if (enabled && "serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/", updateViaCache: "none" })
        .then((reg) => {
          // Keep the offline page in step with the current build, once per visit.
          try {
            if (navigator.onLine && !sessionStorage.getItem("examutor.offline-fresh")) {
              sessionStorage.setItem("examutor.offline-fresh", "1");
              (reg.active ?? navigator.serviceWorker.controller)?.postMessage({ type: "refresh-offline" });
            }
          } catch {
            // sessionStorage blocked: skip the refresh, the install-time copy still works.
          }
        })
        .catch(() => undefined);
    }
    return () => {
      window.removeEventListener("beforeinstallprompt", keep);
      window.removeEventListener("appinstalled", gone);
    };
  }, []);
  return null;
}

/** "Install the app" in the account menu. Renders nothing once Examutor runs as an app. */
export function InstallMenuItem() {
  const { canPrompt, done } = useInstallState();
  const t = useT();
  const [open, setOpen] = useState(false);
  if (done) return null;

  async function install(e: React.MouseEvent<HTMLButtonElement>) {
    e.currentTarget.closest("details")?.removeAttribute("open"); // close the account menu first
    if (offer) {
      const ask = offer;
      offer = null;
      notify();
      await ask.prompt();
      const choice = await ask.userChoice.catch(() => null);
      if (choice?.outcome === "accepted") {
        installed = true;
        notify();
      }
      return;
    }
    setOpen(true);
  }

  return (
    <li>
      <button onClick={install} className="flex min-h-11 w-full items-center gap-2 rounded-full px-4 text-start hover:bg-[#333]">
        <Download aria-hidden className="size-4 text-primary" />
        {t("pwa.installApp")}
        {canPrompt && <span className="sr-only">{t("pwa.opensDialog")}</span>}
      </button>
      {/* In a portal: the account menu is a <details> and must not hide or clip the dialog. */}
      {open && createPortal(<InstallGuide onClose={() => setOpen(false)} />, document.body)}
    </li>
  );
}

/** Step-by-step "Add to Home Screen" guide, in a modal dialog. */
export function InstallGuide({ onClose, platform }: { onClose: () => void; platform?: Platform }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [p] = useState<Platform>(() => platform ?? platformOf(navigator.userAgent, navigator.maxTouchPoints));
  const t = useT();
  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      aria-labelledby="install-title"
      className="m-auto w-[min(26rem,calc(100vw-2rem))] rounded-[var(--radius-lg)] bg-[#232323] p-0 text-foreground ring-2 ring-hairline backdrop:bg-black/70"
    >
      <div className="flex flex-col gap-4 p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <LogoMark className="size-12" />
            <div>
              <h2 id="install-title" className="font-display text-2xl uppercase leading-[0.9] text-heading">{t("pwa.title", { site: SITE_NAME })}</h2>
              <p className="text-sm text-muted-foreground">{t("pwa.sub")}</p>
            </div>
          </div>
          <button onClick={() => ref.current?.close()} aria-label={t("calc.close")} className="grid size-10 shrink-0 place-items-center rounded-full hover:bg-[#333]">
            <X aria-hidden className="size-5" />
          </button>
        </div>
        <ol className="flex flex-col gap-3">
          {steps(p, t).map((s, i) => (
            <li key={i} className="flex items-start gap-3">
              <span aria-hidden className="grid size-7 shrink-0 place-items-center rounded-full bg-primary font-display text-xs text-primary-foreground">{i + 1}</span>
              <span className="pt-0.5">{s}</span>
            </li>
          ))}
        </ol>
        <p className="text-sm text-muted-foreground">
          {t("pwa.footer")}
        </p>
      </div>
    </dialog>
  );
}

function steps(p: Platform, t: T): React.ReactNode[] {
  // Browser button names come from the browser's own menus, so they are translated as the
  // Arabic browser shows them (needs review on a real device).
  const b = (k: string) => <b>{t(`pwa.ui.${k}`, { site: SITE_NAME })}</b>;
  const icon = { share: <Share aria-label={t("pwa.icon.share")} className="inline size-4 align-[-2px]" />,
    add: <SquarePlus aria-label={t("pwa.icon.add")} className="inline size-4 align-[-2px]" />,
    install: <Download aria-label={t("pwa.icon.install")} className="inline size-4 align-[-2px]" /> };
  const v = {
    dots: <b>{"•••"}</b>,
    kebab: <b>{"⋮"}</b>,
    burger: <b>{"≡"}</b>,
    openSafari: b("openSafari"), share: b("share"), addHome: b("addHome"), addHomeLower: b("addHomeLower"), add: b("add"),
    editActions: b("editActions"), webApp: b("webApp"), installApp: b("installApp"), install: b("install"),
    installSite: b("installSite"), cast: b("cast"), installPage: b("installPage"), file: b("file"), addDock: b("addDock"),
    shareIcon: icon.share, addIcon: icon.add, installIcon: icon.install,
  };
  const r = (k: string) => richT(t(`pwa.steps.${k}`, { site: SITE_NAME }), v);
  if (p === "ios-inapp") return [r("inapp1"), r("inapp2"), r("inapp3")];
  if (p === "ios") return [r("ios1"), r("ios2"), r("ios3")];
  if (p === "android") return [r("android1"), r("android2"), r("android3")];
  return [r("desktop1"), r("desktop2"), r("desktop3")];
}
