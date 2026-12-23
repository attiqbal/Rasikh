// Where streams plug into the Today view (B12). Shared file: append one import per stream in
// your own block, for example `import "./today-b3.ts";`, where today-b3.ts calls
// registerTodaySource({ id: "b3.due", audience: ["pupil"], load: ... }). Keep load() fast and
// offline-friendly (return [] when offline); a failing source is skipped, never blocks the view.
import type { TodayItem } from "./today.ts";

// --- B12 block -------------------------------------------------------------------------------

/**
 * Example items for design review (Today with ?preview=1). Clearly labelled on screen as
 * examples; never mixed with real items and never stored.
 */
export function exampleItems(audience: "pupil" | "staff" | "parent", now: Date): TodayItem[] {
  const at = (h: number, m = 0) => {
    const d = new Date(now);
    d.setUTCHours(h - 3, m, 0, 0); // Doha is UTC+3
    return d.toISOString();
  };
  if (audience === "staff") {
    return [
      { id: "l1", source: "example", kind: "lesson", titleKey: "b12.example.lessonFractions", href: "#", startsAt: at(now.getUTCHours() + 3, 0), endsAt: at(now.getUTCHours() + 3, 45), inputs: ["ink"] },
      { id: "c1", source: "example", kind: "check", titleKey: "b12.example.markInk", href: "#", dueAt: at(14), minutes: 20, inputs: ["ink"] },
      { id: "m1", source: "example", kind: "message", titleKey: "b12.example.parentReply", href: "#", dueAt: at(15), minutes: 3 },
      { id: "t1", source: "example", kind: "task", titleKey: "b12.example.planTomorrow", href: "#", dueAt: at(16), minutes: 15 },
    ];
  }
  if (audience === "parent") {
    return [
      { id: "w1", source: "example", kind: "notice", titleKey: "b12.example.weekSummary", href: "#", minutes: 2 },
      { id: "m1", source: "example", kind: "message", titleKey: "b12.example.teacherNote", href: "#", minutes: 1 },
    ];
  }
  return [
    { id: "l1", source: "example", kind: "lesson", titleKey: "b12.example.lessonArabic", href: "#", startsAt: at(now.getUTCHours() + 3, 0), endsAt: at(now.getUTCHours() + 3, 45), inputs: ["ink", "voice"] },
    { id: "t1", source: "example", kind: "task", titleKey: "b12.example.retrieval", href: "#", dueAt: at(13), minutes: 10, inputs: ["ink", "keyboard"] },
    { id: "t2", source: "example", kind: "task", titleKey: "b12.example.reading", href: "#", dueAt: at(18), minutes: 15, inputs: ["voice"] },
  ];
}

// --- end B12 block ---------------------------------------------------------------------------

// --- B1 block: today's lessons ----------------------------------------------------------------
import "./today-b1.ts";
// --- end B1 block -----------------------------------------------------------------------------
// --- B6 block --------------------------------------------------------------------------------
import "./today-b6.ts";
// --- end B6 block ----------------------------------------------------------------------------
// --- work, messages and notices ---------------------------------------------------------------
import "./today-work.ts";
// --- end --------------------------------------------------------------------------------------
