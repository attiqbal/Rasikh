// Where a signed-in person lands. Pure functions (tested in landing.test.ts), shared by the
// sign-in page and the public pages that send a returning visitor straight back into the app.
import type { Me } from "./api.ts";

/** Where to land after sign-in: a learner's (or invited child's) own Home page, otherwise the
 * family dashboard. */
export function homeFor(me: Me | null): string {
  const own = me?.students.find((s) => (s.is_self || s.signs_in_here) && s.consents.guardian_consent);
  return me?.account_type === "learner" && own ? `/app/s/${own.id}` : "/app";
}

/** The ?next= page to return to, but only a page inside the app (never another site). */
export function safeNext(next: string | null): string | null {
  return next && /^\/app(\/|\?|$)/.test(next) ? next : null;
}

/**
 * The package someone picked on the public Packages page before they had an account. It is kept
 * on this device through sign-up and the email confirmation, and used once: the first sign-in
 * opens the payment page with that package chosen, instead of dropping them on Home.
 */
const WANTED = "examutor.package";
export const wantedPackage = {
  set(id: string | null) {
    try {
      if (id && /^[a-z0-9_-]{1,40}$/.test(id)) window.localStorage.setItem(WANTED, id);
    } catch {
      // Storage blocked: they can still pick the package again after signing in.
    }
  },
  take(): string | null {
    try {
      const id = window.localStorage.getItem(WANTED);
      window.localStorage.removeItem(WANTED);
      return id && /^[a-z0-9_-]{1,40}$/.test(id) ? id : null;
    } catch {
      return null;
    }
  },
};

/** After a fresh sign-in: the page they came from, else the package they picked, else their home. */
export function afterFreshSignIn(next: string | null, me: Me | null): string {
  const back = safeNext(next);
  if (back) return back;
  const pkg = me ? wantedPackage.take() : null;
  return pkg ? `/app/packages?package=${encodeURIComponent(pkg)}` : homeFor(me);
}

/** Where to send someone who is already signed in when they open the sign-in page. */
export function afterSignIn(next: string | null, me: Me | null): string {
  return safeNext(next) ?? homeFor(me);
}
