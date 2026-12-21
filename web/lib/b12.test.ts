// B12 experience rules: shortcuts, command bar language, Today ordering and calm rules,
// preferences, voice privacy, and WCAG contrast of every theme's text colours.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { SHORTCUTS, displayCombo, isCharacterShortcut, isTypingTarget, matches } from "./shortcuts.ts";
import { canRun, findClass, findDate, interpret, normalise, registerRunner, runConfirmed } from "./commands.ts";
import { FORBIDDEN_KEYS, inQuietHours, partOfDay, planToday, type TodayItem } from "./today.ts";
import { DEFAULT_PREFERENCES, htmlAttributes, inputModeFrom, layoutFor, readPreferences } from "./preferences.ts";
import { appendTranscript, detectVoice, speechLang, voiceAllowed } from "./voice.ts";

const key = (k: string, mods: Partial<{ metaKey: boolean; ctrlKey: boolean; altKey: boolean; shiftKey: boolean }> = {}) => ({
  key: k, metaKey: false, ctrlKey: false, altKey: false, shiftKey: false, ...mods,
});

test("shortcuts: mod is Cmd on Apple and Ctrl elsewhere", () => {
  assert.ok(matches(key("k", { metaKey: true }), "mod+k", true));
  assert.ok(!matches(key("k", { ctrlKey: true }), "mod+k", true));
  assert.ok(matches(key("k", { ctrlKey: true }), "mod+k", false));
  assert.ok(matches(key("Z", { ctrlKey: true, shiftKey: true }), "mod+shift+z", false));
  assert.ok(!matches(key("z", { ctrlKey: true, shiftKey: true }), "mod+z", false));
  assert.ok(matches(key("?", { shiftKey: true }), "?", false));
  assert.deepEqual(displayCombo("mod+k", true), ["⌘", "K"]);
  assert.deepEqual(displayCombo("mod+shift+z", false), ["Ctrl", "Shift", "Z"]);
});

test("shortcuts: letters never fire while typing, ids are unique", () => {
  assert.ok(isCharacterShortcut("e") && !isCharacterShortcut("mod+k"));
  assert.ok(isTypingTarget({ tagName: "INPUT", type: "text" }));
  assert.ok(isTypingTarget({ tagName: "DIV", isContentEditable: true }));
  assert.ok(!isTypingTarget({ tagName: "INPUT", type: "checkbox" }));
  assert.ok(!isTypingTarget(null));
  assert.equal(new Set(SHORTCUTS.map((s) => s.id)).size, SHORTCUTS.length);
  assert.equal(new Set(SHORTCUTS.map((s) => s.combo)).size, SHORTCUTS.length);
});

const THU = new Date("2026-12-15T09:00:00Z"); // a Tuesday
const classes = [{ id: "c7b", name: "7B" }, { id: "c7a", name: "7A" }, { id: "c10", name: "10-ب" }];
const ctx = { now: THU, classes, audience: "staff" as const };

test("command bar: the English example from the plan", () => {
  const [d] = interpret("set retrieval quiz on fractions for 7B Thursday", ctx);
  assert.equal(d.command, "assign.retrievalQuiz");
  assert.deepEqual(d.fields, { topic: "fractions", classId: "c7b", className: "7B", date: "2026-12-17" });
  assert.deepEqual(d.missing, []);
  assert.equal(d.lang, "en");
});

test("command bar: the same in Arabic, with Arabic digits", () => {
  const [d] = interpret("اختبار استرجاع عن الكسور لصف ٧B يوم الخميس", ctx);
  assert.equal(d.command, "assign.retrievalQuiz");
  assert.equal(d.fields.topic, "الكسور");
  assert.equal(d.fields.classId, "c7b");
  assert.equal(d.fields.date, "2026-12-17");
  assert.equal(d.lang, "ar");
  assert.equal(findClass("للصف 10 ب", classes)?.id, "c10");
});

test("command bar: missing parts are asked for, and nothing runs unseen", async () => {
  const [d] = interpret("retrieval quiz for 7A", ctx);
  assert.deepEqual(d.missing, ["topic", "date"]);
  assert.equal(canRun(d), false);
  const [full] = interpret("retrieval quiz on angles for 7A tomorrow", ctx);
  assert.equal(full.fields.date, "2026-12-16");
  assert.equal(canRun(full), false, "no runner registered yet: preview only");
  let ran = 0;
  registerRunner("assign.retrievalQuiz", async () => { ran++; return { href: "/x" }; });
  assert.equal(canRun(full), true);
  await assert.rejects(runConfirmed(full, false), /confirmed/);
  assert.equal(ran, 0);
  assert.deepEqual(await runConfirmed(full, true), { href: "/x" });
});

test("command bar: navigation by name, filtered by audience", () => {
  assert.equal(interpret("open school", ctx).at(-1)?.fields.href, "/app/school");
  assert.equal(interpret("افتح الخصوصية", ctx)[0]?.fields.href, "/app/privacy");
  assert.equal(interpret("school", { ...ctx, audience: "pupil" }).length, 0);
  assert.equal(interpret("retrieval quiz on x for 7A today", { ...ctx, audience: "pupil" }).length, 0, "pupils cannot assign");
  assert.deepEqual(interpret("   ", ctx), []);
});

test("normalise folds Arabic digits, diacritics and letter variants", () => {
  assert.equal(normalise("  أَحْمَد  ١٢٣ "), "احمد 123");
  assert.equal(findDate("on Sunday", THU)?.date, "2026-12-20");
  assert.equal(findDate("today", THU)?.date, "2026-12-15");
  assert.equal(findDate("no day here", THU), null);
});

const item = (over: Partial<TodayItem>): TodayItem => ({ id: "x", source: "b3", kind: "task", titleKey: "b3.task", href: "/", ...over });

test("Today: now first, then by time, capped, never ranks or streaks", () => {
  const now = new Date("2026-12-15T07:30:00Z"); // 10:30 Doha
  const items = [
    item({ id: "due-thu", dueAt: "2026-12-17T10:00:00Z", minutes: 10 }),
    item({ id: "lesson-now", kind: "lesson", startsAt: "2026-12-15T07:15:00Z", endsAt: "2026-12-15T08:00:00Z" }),
    item({ id: "lesson-done", kind: "lesson", startsAt: "2026-12-15T05:00:00Z", endsAt: "2026-12-15T06:00:00Z" }),
    item({ id: "due-today", dueAt: "2026-12-15T12:00:00Z", minutes: 15 }),
    item({ id: "streak", titleKey: "b3.streakDays" }),
    item({ id: "due-today", dueAt: "2026-12-15T12:00:00Z" }),
    ...Array.from({ length: 6 }, (_, i) => item({ id: `n${i}`, kind: "notice", dueAt: `2026-12-2${i}T00:00:00Z` })),
  ];
  const p = planToday(items, { now, audience: "pupil" });
  assert.deepEqual(p.now.map((i) => i.id), ["lesson-now"]);
  assert.deepEqual(p.next.map((i) => i.id), ["due-today", "due-thu", "n0", "n1"]);
  assert.equal(p.later.length, 4);
  assert.equal(p.minutes, 25);
  assert.ok(![...p.now, ...p.next, ...p.later].some((i) => i.id === "streak" || i.id === "lesson-done"));
  assert.ok(FORBIDDEN_KEYS.test("leaderboardPosition") && FORBIDDEN_KEYS.test("moodToday"));
});

test("Today: quiet hours hide work from pupils, not from staff", () => {
  const night = new Date("2026-12-15T18:30:00Z"); // 21:30 Doha
  const quiet = { start: "20:00", end: "07:00" };
  assert.ok(inQuietHours(night, quiet));
  assert.ok(!inQuietHours(new Date("2026-12-15T06:00:00Z"), quiet));
  const items = [item({ id: "t", dueAt: "2026-12-16T05:00:00Z" }), item({ id: "n", kind: "notice" })];
  assert.deepEqual(planToday(items, { now: night, audience: "pupil", quiet }).next.map((i) => i.id), ["n"]);
  assert.equal(planToday(items, { now: night, audience: "staff", quiet }).next.length, 2);
  assert.equal(partOfDay(new Date("2026-12-15T05:00:00Z")), "morning");
  assert.equal(partOfDay(new Date("2026-12-15T15:00:00Z")), "evening");
});

test("preferences: safe parsing, large type for KG-2, input modes and layouts", () => {
  assert.deepEqual(readPreferences("{bad"), { theme: "dark", size: "normal", contrast: "normal", shortcuts: true });
  assert.equal(readPreferences('{"theme":"neon"}').theme, "dark");
  assert.equal(htmlAttributes(readPreferences(null), { grade: 1 })["data-size"], "large");
  assert.equal(htmlAttributes(readPreferences(null), { grade: 1, sizeChosen: true })["data-size"], "normal");
  assert.equal(inputModeFrom({ type: "pointerdown", pointerType: "pen" }), "pen");
  assert.equal(inputModeFrom({ type: "keydown", key: "Tab" }), "keyboard");
  assert.equal(inputModeFrom({ type: "keydown", key: "a" }), null);
  assert.equal(layoutFor(390, 844, "touch"), "phone");
  assert.equal(layoutFor(820, 1180, "pen"), "tabletPortrait");
  assert.equal(layoutFor(1180, 820, "pen"), "tabletLandscape");
  assert.equal(layoutFor(1440, 900, "mouse"), "laptop");
});

test("voice: pupils only with on-device recognition; text is merged cleanly", async () => {
  assert.equal(speechLang("ar"), "ar-QA");
  assert.ok(voiceAllowed({ available: true, onDevice: true }, "pupil"));
  assert.ok(!voiceAllowed({ available: true, onDevice: false }, "pupil", true));
  assert.ok(!voiceAllowed({ available: true, onDevice: false }, "staff"));
  assert.ok(voiceAllowed({ available: true, onDevice: false }, "staff", true));
  assert.ok(!voiceAllowed({ available: false, onDevice: false }, "staff", true));
  class Local { static available = async () => "available"; }
  class Cloud {}
  assert.deepEqual(await detectVoice(Local, "ar-QA"), { available: true, onDevice: true });
  assert.deepEqual(await detectVoice(Cloud, "ar-QA"), { available: true, onDevice: false });
  assert.deepEqual(await detectVoice(undefined, "ar-QA"), { available: false, onDevice: false });
  assert.equal(appendTranscript("The answer is ", " seven "), "The answer is seven");
  assert.equal(appendTranscript("", "سبعة"), "سبعة");
});

// ---- WCAG 2.2 AA contrast of the light theme's text and UI colours (dark is the poster theme,
// checked when it was made; its new tokens are checked here too).
function hex(c: string): [number, number, number] {
  const h = c.replace("#", "");
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) as [number, number, number];
}
function lum([r, g, b]: [number, number, number]): number {
  const f = (v: number) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}
function ratio(a: string, b: string): number {
  const [x, y] = [lum(hex(a)), lum(hex(b))].sort((m, n) => n - m);
  return (x + 0.05) / (y + 0.05);
}
function block(css: string, selector: string): Record<string, string> {
  const start = css.indexOf(`${selector} {`);
  const body = css.slice(start, css.indexOf("}", start));
  return Object.fromEntries([...body.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map((m) => [m[1], m[2]]));
}

test("light theme meets WCAG 2.2 AA contrast", () => {
  const css = readFileSync(new URL("../styles/tokens.css", import.meta.url), "utf8");
  const L = block(css, ':root[data-theme="light"]');
  for (const bg of ["background", "card", "surface-2"]) {
    for (const fg of ["foreground", "heading", "muted-foreground", "accent", "success", "danger", "warning", "pulse"]) {
      assert.ok(ratio(L[fg], L[bg]) >= 4.5, `${fg} on ${bg}: ${ratio(L[fg], L[bg]).toFixed(2)}`);
    }
    assert.ok(ratio(L.border, L[bg]) >= 3, `border on ${bg}: ${ratio(L.border, L[bg]).toFixed(2)}`);
    assert.ok(ratio(L.ring, L[bg]) >= 3, `focus ring on ${bg}`);
    for (const ink of ["ink-ink", "ink-blue", "ink-red", "ink-green"]) assert.ok(ratio(L[ink], L.paper) >= 4.5, `${ink} on paper`);
  }
  assert.ok(ratio(L["primary-foreground"], L.primary) >= 4.5, "text on the lime button");
  assert.ok(ratio(L["accent-foreground"], L.accent) >= 4.5, "text on accent");
  const D = block(css, ":root");
  for (const ink of ["ink-ink", "ink-blue", "ink-red", "ink-green"]) assert.ok(ratio(D[ink], D.paper) >= 4.5, `dark ${ink} on paper`);
});

test("large type follows the school's limit (item 27)", () => {
  const p = { ...DEFAULT_PREFERENCES };
  assert.equal(htmlAttributes(p, { grade: 4 })["data-size"], "normal");
  assert.equal(htmlAttributes(p, { grade: 4, largeTypeMaxGrade: 4 })["data-size"], "large");
  assert.equal(htmlAttributes(p, { grade: 1, largeTypeMaxGrade: 0 })["data-size"], "normal");
});

test("live refresh runs only in a visible tab, once per interval (item 21)", async () => {
  const { refreshDue, LIVE_REFRESH_MS } = await import("./live-refresh.ts");
  assert.equal(refreshDue(true, 0, LIVE_REFRESH_MS), true);
  assert.equal(refreshDue(true, 0, LIVE_REFRESH_MS - 1), false);
  assert.equal(refreshDue(false, 0, LIVE_REFRESH_MS * 10), false);
});
