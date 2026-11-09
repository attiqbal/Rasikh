// Where a signed-in person lands. Pure functions (tested in landing.test.ts), shared by the
// sign-in page and the public pages that send a returning visitor straight back into the app.
import type { Me } from "./api.ts";

/** Where to land after sign-in: a learner's (or invited child's) own Today page, otherwise the
 * family dashboard. */
export function homeFor(me: Me | null): string {
  const own = me?.students.find((s) => (s.is_self || s.signs_in_here) && s.consents.guardian_consent);
  return me?.account_type === "learner" && own ? `/app/s/${own.id}` : "/app";
}

/** The ?next= page to return to, but only a page inside the app (never another site). */
export function safeNext(next: string | null): string | null {
  return next && /^\/app(\/|\?|$)/.test(next) ? next : null;
}

/** Where to send someone who is already signed in when they open the sign-in page. */
export function afterSignIn(next: string | null, me: Me | null): string {
  return safeNext(next) ?? homeFor(me);
}
