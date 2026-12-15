// Command bar language (B12). A teacher types or says, in Arabic or English, "set retrieval quiz
// on fractions for 7B Thursday" and sees a preview before anything happens. Parsing is
// deterministic (no AI): it is fast, works offline, and never surprises. When nothing matches,
// the bar falls back to search and navigation. Streams register what a command does (B3 owns
// assignments); B12 owns the parsing, the preview shape and the rule that nothing runs unseen.

export type Lang = "ar" | "en";

/** Arabic-Indic and Persian digits to ASCII, and common Arabic letter variants folded. */
export function normalise(text: string): string {
  return text
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06f0))
    .replace(/[ً-ْـ]/g, "") // diacritics and tatweel
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/\s+/g, " ")
    .trim();
}

export function detectLang(text: string): Lang {
  return /[؀-ۿ]/.test(text) ? "ar" : "en";
}

// ---------------------------------------------------------------------------------------------
// Dates: weekday names, today and tomorrow. Qatar's school week is Sunday to Thursday.

const WEEKDAYS: Record<string, number> = {
  sunday: 0, sun: 0, monday: 1, mon: 1, tuesday: 2, tue: 2, tues: 2, wednesday: 3, wed: 3,
  thursday: 4, thu: 4, thur: 4, thurs: 4, friday: 5, fri: 5, saturday: 6, sat: 6,
  "الاحد": 0, "الاثنين": 1, "الثلاثاء": 2, "الاربعاء": 3, "الخميس": 4, "الجمعة": 5, "الجمعه": 5, "السبت": 6,
};
const TODAY = ["today", "اليوم"];
const TOMORROW = ["tomorrow", "غدا", "بكرة", "بكره"];

const iso = (d: Date) => d.toISOString().slice(0, 10);

/** The next date (today counts) for a weekday word, or today/tomorrow. Null if none. */
export function findDate(text: string, now: Date): { date: string; word: string } | null {
  const words = normalise(text).toLowerCase().split(/[\s,،.]+/);
  for (const raw of words) {
    const w = raw.replace(/^(يوم|ل|ب)(?=ال)/, "");
    const base = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
    if (TODAY.includes(w)) return { date: iso(base), word: raw };
    if (TOMORROW.includes(w)) {
      base.setUTCDate(base.getUTCDate() + 1);
      return { date: iso(base), word: raw };
    }
    if (w in WEEKDAYS) {
      const diff = (WEEKDAYS[w] - base.getUTCDay() + 7) % 7;
      base.setUTCDate(base.getUTCDate() + diff);
      return { date: iso(base), word: raw };
    }
  }
  return null;
}

// ---------------------------------------------------------------------------------------------
// Classes: "7B", "7-B", "Grade 7B", "٧ب", "7 ب". Matched against the teacher's own classes only.

export type ClassOption = { id: string; name: string };

const classKey = (s: string) => normalise(s).toLowerCase().replace(/^(grade|year|الصف|صف)\s*/, "").replace(/[\s\-_/]/g, "");

export function findClass(text: string, classes: ClassOption[]): ClassOption | null {
  const t = normalise(text).toLowerCase();
  const tokens = t.split(/\s+/);
  // Try two-token joins first ("7 ب"), then single tokens, longest class names first.
  const grams = [...tokens.slice(0, -1).map((x, i) => `${x}${tokens[i + 1]}`), ...tokens].map((g) => g.replace(/^(لصف|للصف|صف|ل)/, ""));
  const sorted = [...classes].sort((a, b) => classKey(b.name).length - classKey(a.name).length);
  for (const c of sorted) {
    const k = classKey(c.name);
    if (k && grams.some((g) => g.replace(/[\-_/]/g, "") === k)) return c;
  }
  return null;
}

// ---------------------------------------------------------------------------------------------
// Commands.

export type Draft = {
  /** Which command matched, for example "assign.retrievalQuiz". */
  command: string;
  lang: Lang;
  fields: Record<string, string>;
  /** Required fields still missing; the preview asks for them and the run button stays off. */
  missing: string[];
};

export type CommandSpec = {
  id: string;
  /** Who may see it. */
  audience: "staff" | "pupil" | "all";
  parse(text: string, ctx: ParseContext): Draft | null;
};

export type ParseContext = { now: Date; classes: ClassOption[]; audience: "staff" | "pupil" | "parent" };

const RETRIEVAL = [
  /(?:set|create|make|give)?\s*(?:a\s+)?(?:retrieval|recall|review)\s+(?:quiz|check|practice)(?:\s+(?:on|about)\s+(?<topic>.+?))?(?=\s+(?:for|to)\s+|\s+(?:on\s+)?(?:today|tomorrow|sun|mon|tue|wed|thu|fri|sat)\w*\b|$)/i,
  /(?:اختبار|اختبر|مراجعة|تمرين)\s+(?:استرجاع|استذكار|مراجعة)(?:\s+(?:عن|في|على|حول)\s+(?<topic>.+?))?(?=\s+(?:ل|لصف|للصف|صف)|\s+(?:يوم\s+)?(?:ال)?(?:احد|اثنين|ثلاثاء|اربعاء|خميس|جمعة|سبت|غدا|اليوم)|$)/,
];

export const retrievalQuiz: CommandSpec = {
  id: "assign.retrievalQuiz",
  audience: "staff",
  parse(text, ctx) {
    const t = normalise(text);
    const m = RETRIEVAL.map((r) => t.match(r)).find(Boolean);
    if (!m) return null;
    const fields: Record<string, string> = {};
    const topic = m.groups?.topic?.trim();
    if (topic) fields.topic = topic;
    const cls = findClass(t, ctx.classes);
    if (cls) { fields.classId = cls.id; fields.className = cls.name; }
    const date = findDate(t, ctx.now);
    if (date) fields.date = date.date;
    const missing = ["topic", "classId", "date"].filter((k) => !fields[k]);
    return { command: this.id, lang: detectLang(text), fields, missing };
  },
};

/** Places anyone can jump to by name. Streams add theirs with registerPlace. */
export type Place = { id: string; href: string; words: string[]; audience: "staff" | "pupil" | "parent" | "all"; label: string };

const PLACES: Place[] = [
  { id: "today", href: "/app/today", words: ["today", "home", "اليوم", "الرئيسية"], audience: "all", label: "b12.places.today" },
  { id: "school", href: "/app/school", words: ["school", "classes", "class", "المدرسة", "الصفوف", "صفوفي"], audience: "staff", label: "b12.places.school" },
  { id: "pupil", href: "/app/pupil", words: ["my work", "tasks", "practice", "مهامي", "عملي", "تمرين"], audience: "pupil", label: "b12.places.myWork" },
  { id: "privacy", href: "/app/privacy", words: ["privacy", "my data", "الخصوصية", "بياناتي"], audience: "all", label: "b12.places.privacy" },
  { id: "account", href: "/app/account", words: ["account", "settings", "password", "الحساب", "الاعدادات"], audience: "all", label: "b12.places.account" },
];

export function registerPlace(p: Place): void {
  if (!PLACES.some((x) => x.id === p.id)) PLACES.push(p);
}

export function places(audience: ParseContext["audience"]): Place[] {
  return PLACES.filter((p) => p.audience === "all" || p.audience === audience);
}

export const goTo: CommandSpec = {
  id: "go",
  audience: "all",
  parse(text, ctx) {
    const t = normalise(text).toLowerCase().replace(/^(open|go to|show|افتح|اذهب الى|اعرض)\s+/, "");
    if (!t) return null;
    const hit = places(ctx.audience).find((p) => p.words.some((w) => normalise(w).toLowerCase() === t || (t.length >= 3 && normalise(w).toLowerCase().startsWith(t))));
    return hit ? { command: this.id, lang: detectLang(text), fields: { place: hit.id, href: hit.href }, missing: [] } : null;
  },
};

const COMMANDS: CommandSpec[] = [retrievalQuiz, goTo];

/** Streams add commands here (for example B5 "message 7B parents"). Ids are unique. */
export function registerCommand(spec: CommandSpec): void {
  if (!COMMANDS.some((c) => c.id === spec.id)) COMMANDS.splice(COMMANDS.length - 1, 0, spec);
}

/** All drafts that match, most specific first. Navigation comes last. */
export function interpret(text: string, ctx: ParseContext): Draft[] {
  if (!text.trim()) return [];
  return COMMANDS.filter((c) => c.audience === "all" || c.audience === ctx.audience)
    .map((c) => c.parse(text, ctx))
    .filter((d): d is Draft => d !== null);
}

// ---------------------------------------------------------------------------------------------
// Running. A command runs only after the person has seen its preview and pressed the button,
// and only when nothing required is missing. Runners are registered by the stream that owns the
// action; until then the preview says "coming soon" and nothing happens.

export type Runner = (draft: Draft) => Promise<{ href?: string }>;
const RUNNERS = new Map<string, Runner>();

export function registerRunner(command: string, run: Runner): void {
  RUNNERS.set(command, run);
}

export function canRun(draft: Draft): boolean {
  return draft.missing.length === 0 && (draft.command === "go" || RUNNERS.has(draft.command));
}

export async function runConfirmed(draft: Draft, confirmed: boolean): Promise<{ href?: string }> {
  if (!confirmed) throw new Error("commands run only after the preview is confirmed");
  if (!canRun(draft)) throw new Error(`command ${draft.command} cannot run yet`);
  if (draft.command === "go") return { href: draft.fields.href };
  return RUNNERS.get(draft.command)!(draft);
}

// --- B1 block: timetable places --------------------------------------------------------------
registerPlace({ id: "b1.myWeek", href: "/app/timetable", words: ["timetable", "my week", "schedule", "الجدول", "جدولي", "اسبوعي"], audience: "staff", label: "b1.places.myWeek" });
registerPlace({ id: "b1.myTimetable", href: "/app/timetable", words: ["timetable", "my timetable", "schedule", "الجدول", "جدولي", "حصصي"], audience: "pupil", label: "b1.places.myTimetable" });
// --- end B1 block ----------------------------------------------------------------------------
// ---- B11 (AI subject): the AI lab, open to pupils and staff. ------------------------------
registerPlace({ id: "ai-lab", href: "/app/ai-lab", words: ["ai lab", "ai", "مختبر الذكاء الاصطناعي", "الذكاء الاصطناعي"], audience: "all", label: "b11.title" });
// --- B10 block -------------------------------------------------------------------------------
registerPlace({ id: "passport", href: "/app/passport", words: ["passport", "badges", "exam prep", "sat", "جواز", "أوسمة", "اوسمة", "الاستعداد للاختبارات"], audience: "pupil", label: "b10.passport.link" });
// --- end B10 block ---------------------------------------------------------------------------
