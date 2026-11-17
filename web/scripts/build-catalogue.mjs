// Builds web/lib/catalogue.json: the exam list from content/exams.json (public fields only) and
// the public course outline of the SAT (sections, domains, skills, lesson titles, video counts,
// reviewed trap names, study plans) from content/sat. The web image is built from web/ only,
// so the outline is checked in; `npm test` fails if it drifts from content/.
//
//   node scripts/build-catalogue.mjs          write lib/catalogue.json
//   node scripts/build-catalogue.mjs --check  exit 1 if lib/catalogue.json is stale
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const content = join(web, "..", "content");
const sat = join(content, "sat");
const read = (p) => JSON.parse(readFileSync(join(sat, p), "utf8"));

// The public outline of any exam with a content folder, built from its own blueprint, so a second
// course page needs no SAT-specific code. Sections come from test_structure.json (SAT modules or
// GRE parts); sections without questions (GRE Analytical Writing) list their skills but no counts.
// Exams that are neither live nor listed are never written to the web bundle: this function lets
// them be checked in tests before Atif lists them.
export function buildExamOutline(examId) {
  const registry = JSON.parse(readFileSync(join(content, "exams.json"), "utf8")).exams;
  const entry = registry.find((e) => e.id === examId);
  if (!entry) throw new Error(`unknown exam ${examId}`);
  const dir = join(content, entry.content_dir);
  const rd = (p) => JSON.parse(readFileSync(join(dir, p), "utf8"));
  const structure = rd("blueprint/test_structure.json");
  const skills = rd("blueprint/skills.json").skills;
  const lessonDir = join(dir, "lessons");
  const lessons = Object.fromEntries(
    readdirSync(lessonDir).filter((f) => f.endsWith(".json"))
      .map((f) => JSON.parse(readFileSync(join(lessonDir, f), "utf8")))
      .map((l) => [l.skill_id, { title: l.title, summary: l.summary, minutes: l.minutes }]),
  );
  const pretty = (id) => id.split("_").map((w, i) => (i === 0 ? w[0].toUpperCase() + w.slice(1) : w)).join(" ");
  // Non-adaptive professional exams (CFA) have sessions, not sections: their outline is one entry
  // per topic area, in the study order of the learning path, with the official weight range.
  let sectionList = structure.sections;
  if (!sectionList) {
    const path = existsSync(join(dir, "learning_path.json")) ? rd("learning_path.json") : null;
    const order = path ? path.study_order : [...new Set(skills.map((k) => k.section))];
    const weights = Object.fromEntries([...(structure.topic_weights ?? []).map((w) => [w.topic, w.weight]),
      ...(structure.pathways ?? []).map((p) => [p.code, p.weight])]);
    const pathways = new Set((path?.subjects ?? []).filter((s) => s.pathway).map((s) => s.id));
    sectionList = order.map((t) => ({ section: t, weight: weights[t] ?? null, pathway: pathways.has(t) }));
  }
  const sections = sectionList.map((s) => {
    const domains = s.domains ?? [...new Set(skills.filter((k) => k.section === s.section).map((k) => k.domain))];
    return {
      id: s.section,
      name: s.weight !== undefined ? domains[0] : pretty(s.section),
      ...(s.weight !== undefined ? { weight: s.weight, pathway: s.pathway } : {}),
      minutes: s.minutes ?? null,
      questions: s.questions ?? null,
      domains: domains.map((d) => ({
        name: d,
        skills: skills.filter((k) => k.section === s.section && k.domain === d).map((k) => ({
          id: k.skill_id, name: k.name, description: k.description, lesson: lessons[k.skill_id] ?? null,
        })),
      })),
    };
  });
  // Lecture videos per skill, when the exam has a catalogue of them (GRE, GMAT).
  const videoFile = join(dir, "videos", "video_catalogue.json");
  const videos = existsSync(videoFile) ? JSON.parse(readFileSync(videoFile, "utf8")).videos : [];
  for (const s of sections) for (const d of s.domains) for (const k of d.skills) {
    k.videos = videos.filter((v) => v.skill_id === k.id).length;
  }
  return {
    exam: examId,
    total_minutes: structure.total_minutes ?? null,
    sections,
    totals: { skills: skills.length, lessons: Object.keys(lessons).length, videos: videos.length },
  };
}

export function buildCatalogue() {
  const structure = read("blueprint/test_structure.json");
  const skills = read("blueprint/skills.json").skills;
  const videos = read("plans/video_catalogue.json").videos;
  const lessons = Object.fromEntries(
    readdirSync(join(sat, "lessons"))
      .filter((f) => f.endsWith(".json"))
      .map((f) => read(`lessons/${f}`))
      .map((l) => [l.skill_id, { title: l.title, summary: l.summary, minutes: l.minutes }]),
  );
  // Reviewed trap pages per skill, so a lesson can point at the traps that show up on it.
  const traps = readdirSync(join(sat, "traps"))
    .filter((f) => f.endsWith(".json"))
    .map((f) => read(`traps/${f}`))
    .filter((t) => t.status === "approved")
    .sort((a, b) => a.code.localeCompare(b.code));
  const trapsFor = (id) => traps.filter((t) => (t.skills ?? []).includes(id)).map((t) => ({ code: t.code, name: t.name }));
  const videoCount = (id) => videos.filter((v) => v.skill_id === id).length;
  const sections = structure.sections.map((s) => ({
    id: s.section,
    name: s.section === "math" ? "Math" : "Reading and Writing",
    minutes: s.minutes,
    modules: s.modules,
    questions: s.questions,
    domains: s.domains.map((d) => ({
      name: d,
      skills: skills
        .filter((k) => k.section === s.section && k.domain === d)
        .map((k) => ({
          id: k.skill_id,
          name: k.name,
          description: k.description,
          lesson: lessons[k.skill_id] ?? null,
          videos: videoCount(k.skill_id),
          traps: trapsFor(k.skill_id),
        })),
    })),
  }));
  const plans = ["sprint", "prep", "mastery"].map((p) => {
    const plan = read(`plans/${p}.json`);
    return {
      id: plan.plan_id,
      title: plan.title,
      days: plan.days,
      minutes_per_day: plan.target_minutes_per_day,
      mocks: plan.mocks,
      summary: plan.summary,
      best_for: plan.best_for,
    };
  });
  // Planned exams that are not listed stay out of the web bundle entirely.
  const exams = JSON.parse(readFileSync(join(content, "exams.json"), "utf8"))
    .exams.filter((e) => e.status === "live" || e.listed)
    .map(({ id, name, short, status, audience, tagline, score_label, disclaimer, stage, subject }) => ({
      id, name, short, status, audience, tagline, score_label, disclaimer, stage, subject,
    }));
  // The learning path (content/sat/learning_path.json): subjects, units in teaching order, the
  // basics videos of each unit (with titles from both video catalogues) and its skills, plus the
  // exam guide (how the digital SAT works, test-day skills) for the Mock tab.
  const allVideos = [...videos, ...read("videos/video_catalogue_extra.json").videos];
  const vid = (label) => {
    const v = allVideos.find((x) => x.label === label);
    if (!v) throw new Error(`learning_path.json names an unknown video ${label}`);
    return { label, title: v.title, seconds: v.seconds };
  };
  const rawPath = read("learning_path.json");
  const unit = (u) => ({ id: u.id, title: u.title, summary: u.summary, basics: u.basics.map(vid), skills: u.skills });
  const path = {
    version: rawPath.path_version,
    subjects: rawPath.subjects.map((s) => ({ id: s.id, name: s.name, goal: s.goal, units: s.units.map(unit) })),
    // Everything about the test itself, shown on the Mock tab.
    exam_guide: { title: rawPath.exam_guide.title, summary: rawPath.exam_guide.summary, units: rawPath.exam_guide.units.map(unit) },
  };
  // Outlines of the other live courses (GRE, GMAT), for their public course pages and for
  // section names inside the app. The SAT's outline stays in `sections` below.
  const outlines = Object.fromEntries(
    exams.filter((e) => e.status === "live" && e.id !== "sat").map((e) => [e.id, buildExamOutline(e.id)]),
  );
  // Hand-built learning paths of the other live courses (content/<exam>/learning_path.json):
  // units in teaching order, each with a unit check unless it says `check: false` (an essay unit).
  const paths = Object.fromEntries(
    exams.filter((e) => e.status === "live" && e.id !== "sat")
      .filter((e) => existsSync(join(content, e.id, "learning_path.json")))
      .map((e) => {
        const dir = join(content, e.id);
        const raw = JSON.parse(readFileSync(join(dir, "learning_path.json"), "utf8"));
        const vfile = join(dir, "videos", "video_catalogue.json");
        const vids = existsSync(vfile) ? JSON.parse(readFileSync(vfile, "utf8")).videos : [];
        const v = (label) => {
          const x = vids.find((y) => y.label === label);
          if (!x) throw new Error(`${e.id} learning_path.json names an unknown video ${label}`);
          return { label, title: x.title, seconds: x.seconds };
        };
        const u = (x) => ({ id: x.id, title: x.title, summary: x.summary, basics: x.basics.map(v), skills: x.skills, ...(x.check === false ? { check: false } : {}) });
        return [e.id, {
          version: raw.path_version,
          subjects: raw.subjects.map((x) => ({ id: x.id, name: x.name, goal: x.goal, units: x.units.map(u) })),
          exam_guide: { title: raw.exam_guide.title, summary: raw.exam_guide.summary, units: raw.exam_guide.units.map(u) },
        }];
      }),
  );
  return {
    note: "Generated by scripts/build-catalogue.mjs from content/. Do not edit by hand.",
    path,
    paths,
    exams,
    outlines,
    sections,
    orientation: videos.filter((v) => v.kind === "intro").map((v) => ({ title: v.title, seconds: v.seconds })),
    totals: {
      skills: skills.length,
      lessons: Object.keys(lessons).length,
      videos: videos.length,
    },
    plans,
  };
}

const out = join(web, "lib", "catalogue.json");
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const text = JSON.stringify(buildCatalogue(), null, 1) + "\n";
  if (process.argv.includes("--check")) {
    if (readFileSync(out, "utf8") !== text) {
      console.error("lib/catalogue.json is out of date: run node scripts/build-catalogue.mjs");
      process.exit(1);
    }
  } else {
    writeFileSync(out, text);
  }
}
