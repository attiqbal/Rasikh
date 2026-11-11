# Installable app (PWA) and offline study

Status: built on a branch, not deployed (2026-11-11). Android, iPhone, iPad and desktop browsers can
add Examutor to the home screen; it opens full screen like an app. No app store, no second codebase.

## What is in it

| Piece | Where |
| --- | --- |
| Web manifest (standalone, dark `#141414`, start at `/app`, shortcuts to Learn, Practice, Mock) | `web/app/manifest.ts` |
| Icons from the logo: rounded 192/512, maskable 192/512, Apple touch 180 | `web/scripts/make-icons.mjs` writes `web/public/icons/*` and `web/app/apple-icon.png` |
| iPhone tags (`apple-mobile-web-app-*`, black status bar), safe-area padding, installed-mode landscape insets | `web/app/layout.tsx`, `web/app/globals.css` |
| Install entry: "Install the app" in the account menu (hidden once installed) | `web/components/pwa.tsx` |
| Android and desktop Chrome/Edge: keeps `beforeinstallprompt` and opens the browser's install dialog from that menu item. No pop-up, no banner | same |
| iPhone/iPad, in-app browsers (Instagram etc.), Android and desktop: step-by-step "Add to Home Screen" dialog | same |
| Service worker | `web/public/sw.js` |
| Offline page (flashcards, calculator, formula sheet, mock-clock note) | `web/app/offline/page.tsx`, `web/components/offline-study.tsx` |
| Offline flashcards (deck kept on device, review queue) | `web/lib/offline-cards.ts`, `web/lib/offline-sync.ts` |

## Service worker rules (safety first)

1. `/api/*` and `/videos/*` are never touched. Account data, answers, scores and exam state always come live from the server, so nothing stale can be shown and the server stays the only exam clock (invariants 1, 5).
2. No page (HTML) is cached except `/offline`. A page that cannot load gets `/offline` at the same address.
3. Only `/_next/static/*` (content-hashed) and `/icons/*` are cache-first.
4. Sign-out wipes the offline deck and review queue on the device and clears the worker's caches.
5. `sw.js` is served `no-cache` so a fix reaches installed apps at once. The worker registers only in production builds (`NEXT_PUBLIC_EXAMUTOR_SW=1` turns it on in dev).

## Behaviour when installed or offline

- **Mocks.** Unchanged rules: the clock is the server's and keeps running offline; picked answers queue on the device (existing outbox) and are sent on reconnect; the server refuses anything after the deadline. New: when the app comes back from the background the mock re-syncs at once (`visibilitychange`), so the shown time is the server's. The offline page tells students what to do. The mock never works from a cached page.
- **Flashcards.** Up to 30 due cards are saved on the device each time the page loads online (valid 7 days). Offline reviews are queued, each with its own `Idempotency-Key`; they go to the server when back online. The server still applies the Leitner schedule (`/flashcards/{id}/review` now accepts an optional `Idempotency-Key`; a resend counts once, test added).
- **Calculator and formula sheet.** The built-in calculator and the formula list are in the app bundle and work offline. Desmos still needs the network and already falls back to the built-in one.
- **Phones.** The tab bar, tutor button, calculator panel and page padding respect the safe areas.

## Locked server note

`deploy/Caddyfile` leaves `/manifest.webmanifest`, `/icons/*` and `/apple-icon.png` outside the password prompt, because browsers fetch the manifest without credentials and Android would never offer "Install" otherwise. They hold only the name, colours and logo. Everything else stays locked. Not yet tested against a live Caddy (validate with `caddy validate` before deploying). Installing also needs HTTPS, which the examutor.com address has.

## Not done / decisions

- No push notifications, no background sync, no offline lessons, videos or practice sets (the answer keys and timed content stay online-only on purpose).
- Reinstall icons by running `node scripts/make-icons.mjs` if the logo changes.
- iOS install steps are shown from the menu; Safari offers no install event, so there is no automatic prompt there.

## Checks run

Lighthouse (PWA, Best Practices, Accessibility) 100 on `/` and `/offline`; installable-manifest, maskable icon, splash and theme colour pass. Browser checks in `web/e2e/pwa.spec.ts` (manifest, offline fallback, offline flashcards and sync, nothing from `/api/` cached, iPhone guide, axe). Backend and web gates green.
