// Builds web/lib/legal.json: the public legal documents (Terms, Privacy and the rest) from
// docs/legal/*.md, as small blocks the /legal pages render. The web image is built from web/ only,
// so the result is checked in; `npm test` fails if it drifts from docs/legal.
//
//   node scripts/build-legal.mjs          write lib/legal.json
//   node scripts/build-legal.mjs --check  exit 1 if lib/legal.json is stale
//
// Only the documents listed in DOCS are published. Internal files (review notes, the reviewer
// agreement, the security commitments) never reach the bundle, and a document that still carries
// a reviewer marker or an unfilled placeholder stops the build.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const legal = join(web, "..", "docs", "legal");

/** slug (the page is /legal/<slug>), source file, and the one-line summary for the index and meta. */
export const DOCS = [
  { slug: "terms", file: "terms-of-service.md", summary: "The agreement between you and Examutor: accounts, fair use, mock exam rules, payments and refunds." },
  { slug: "privacy", file: "privacy-policy.md", summary: "What we collect, why, who processes it, how long we keep it and the rights you have." },
  { slug: "cookies", file: "cookie-notice.md", summary: "The essential cookie and browser storage the site uses. No advertising or tracking cookies." },
  { slug: "guardian-consent", file: "guardian-consent.md", summary: "What a parent or guardian agrees to before a student under 18 can save any work." },
  { slug: "student-notice", file: "student-notice.md", summary: "A short, plain-language note for students about what we keep and who can see it." },
  { slug: "ai-tutor", file: "ai-tutor-terms.md", summary: "How the optional AI tutor works, what is sent to the AI provider and how to switch it off." },
  { slug: "data-retention", file: "data-retention-policy.md", summary: "How long each kind of data is kept and how deletion requests are handled." },
  { slug: "subprocessors", file: "subprocessors.md", summary: "The outside providers that process data for us, what they handle and where." },
];
const slugOf = Object.fromEntries(DOCS.map((d) => [d.file, d.slug]));

/** Inline markdown (bold, links, code) to spans. Links to unpublished files become plain text. */
function inline(text) {
  const out = [];
  const re = /\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)]+)\)|`([^`]+)`/g;
  let last = 0;
  for (let m; (m = re.exec(text)); ) {
    if (m.index > last) out.push({ text: text.slice(last, m.index) });
    if (m[1] !== undefined) out.push({ text: m[1], b: true });
    else if (m[2] !== undefined) {
      const target = m[3];
      if (/^https?:|^mailto:/.test(target)) out.push({ text: m[2], href: target });
      else if (slugOf[target]) out.push({ text: m[2], href: `/legal/${slugOf[target]}` });
      else out.push({ text: m[2] });
    } else out.push({ text: m[4] });
    last = re.lastIndex;
  }
  if (last < text.length) out.push({ text: text.slice(last) });
  return out;
}

const cells = (line) => line.trim().replace(/^\||\|$/g, "").split("|").map((c) => inline(c.trim()));

export function parse(md, file = "") {
  if (/LAWYER|DRAFT,|\[[A-Z][A-Z /,-]{3,}\]/.test(md)) throw new Error(`${file}: reviewer note or unfilled placeholder in a published document`);
  const lines = md.split("\n");
  const title = lines[0].replace(/^#\s+/, "").trim();
  if (!lines[0].startsWith("# ")) throw new Error(`${file}: first line must be the title`);
  const blocks = [];
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i].trim();
    if (!line) continue;
    if (line.startsWith("## ")) blocks.push({ t: "h2", text: line.slice(3) });
    else if (line.startsWith("|")) {
      const rows = [];
      for (; i < lines.length && lines[i].trim().startsWith("|"); i++) rows.push(lines[i]);
      i--;
      blocks.push({ t: "table", head: cells(rows[0]), rows: rows.slice(2).map(cells) });
    } else if (/^(-|\d+\.)\s/.test(line)) {
      const ordered = /^\d+\.\s/.test(line);
      const items = [];
      for (; i < lines.length && /^(-|\d+\.)\s/.test(lines[i].trim()); i++)
        items.push(inline(lines[i].trim().replace(/^(-|\d+\.)\s+(\[ \]\s+)?/, "")));
      i--;
      blocks.push({ t: ordered ? "ol" : "ul", items });
    } else blocks.push({ t: "p", inl: inline(line) });
  }
  return { title, blocks };
}

export function buildLegal() {
  return {
    docs: DOCS.map((d) => ({ slug: d.slug, summary: d.summary, ...parse(readFileSync(join(legal, d.file), "utf8"), d.file) })),
  };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const out = join(web, "lib", "legal.json");
  const text = JSON.stringify(buildLegal(), null, 1) + "\n";
  if (process.argv.includes("--check")) {
    if (readFileSync(out, "utf8") !== text) {
      console.error("lib/legal.json is stale: run `npm run legal` in web/");
      process.exit(1);
    }
  } else {
    writeFileSync(out, text);
    console.log(`wrote ${out} (${(text.length / 1024).toFixed(1)} KB)`);
  }
}
