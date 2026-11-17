import assert from "node:assert/strict";
import { test } from "node:test";
import type { Me } from "./api.ts";
import { afterFreshSignIn, afterSignIn, homeFor, safeNext, wantedPackage } from "./landing.ts";

const student = (id: string, is_self: boolean, consent = true) =>
  ({ id, is_self, consents: { guardian_consent: consent } }) as unknown as Me["students"][number];
const me = (account_type: string, students: Me["students"]) => ({ account_type, students }) as unknown as Me;

test("a learner lands on their own Today page, a parent on the family dashboard", () => {
  assert.equal(homeFor(me("learner", [student("s1", true)])), "/app/s/s1");
  assert.equal(homeFor(me("parent", [student("s1", false)])), "/app");
  assert.equal(homeFor(me("learner", [student("s1", true, false)])), "/app");
  assert.equal(homeFor(null), "/app");
});

test("an invited child who signs in here lands on their own Today page", () => {
  const child = { ...student("c1", false), signs_in_here: true } as unknown as Me["students"][number];
  assert.equal(homeFor(me("learner", [child])), "/app/s/c1");
});

test("next only ever points inside the app", () => {
  assert.equal(safeNext("/app/s/s1/learn"), "/app/s/s1/learn");
  assert.equal(safeNext("/app?x=1"), "/app?x=1");
  assert.equal(safeNext("/app"), "/app");
  for (const bad of ["https://evil.example/app", "//evil.example/app", "/apple", "/sign-in", "", null]) {
    assert.equal(safeNext(bad), null, String(bad));
  }
});

test("an already signed-in visitor on the sign-in page goes back where they were, else home", () => {
  const learner = me("learner", [student("s1", true)]);
  assert.equal(afterSignIn("/app/practice", learner), "/app/practice");
  assert.equal(afterSignIn("https://evil.example", learner), "/app/s/s1");
  assert.equal(afterSignIn(null, learner), "/app/s/s1");
});

test("a package picked before sign-up opens the payment page once, after the first sign-in", () => {
  const store = new Map<string, string>();
  (globalThis as { window?: unknown }).window = {
    localStorage: {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
    },
  };
  try {
    const learner = me("learner", [student("s1", true)]);
    wantedPackage.set("prep");
    assert.equal(afterFreshSignIn("/app/s/s1/plan", learner), "/app/s/s1/plan"); // the page they came from wins
    assert.equal(afterFreshSignIn(null, learner), "/app/packages?package=prep");
    assert.equal(afterFreshSignIn(null, learner), "/app/s/s1"); // used once
    wantedPackage.set("../evil?x=1");
    assert.equal(afterFreshSignIn(null, learner), "/app/s/s1");
    wantedPackage.set("prep");
    assert.equal(afterFreshSignIn(null, null), "/app"); // not signed in: nothing is used up
    assert.equal(wantedPackage.take(), "prep");
  } finally {
    delete (globalThis as { window?: unknown }).window;
  }
});
