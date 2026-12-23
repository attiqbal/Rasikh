// The class page tabs (Rasikh 2031 B1 owns the list). B2 and B3 set `ready: true` on their own
// line when their pages land; a tab that is not ready shows as "coming" and links nowhere.

/** The class page tabs (B1 owns the list; B2 and B3 flip `ready` when their pages land). */
export type ClassTab = { key: string; path: string; ready: boolean };
export const CLASS_TABS: ClassTab[] = [
  { key: "overview", path: "", ready: true },
  { key: "lessons", path: "/lessons", ready: true }, // B2
  { key: "resources", path: "/resources", ready: true }, // B2
  { key: "assignments", path: "/assignments", ready: true }, // B3
  { key: "grades", path: "/grades", ready: true }, // B3
  { key: "learning", path: "/learning", ready: true }, // WS4 learning loop
  { key: "pupils", path: "/pupils", ready: true }, // WS3 roster and sign-ins
  { key: "study", path: "/study", ready: true }, // study space (notebooks)
  { key: "copilot", path: "/copilot", ready: true }, // B9 teacher copilot and pupil AI log
  { key: "families", path: "/families", ready: true }, // B5 parents, messages, portfolio
  { key: "support", path: "/support", ready: true }, // B9 class pulse and early warning
];
