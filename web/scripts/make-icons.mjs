// Draws the installable-app icons (PWA) from the Examutor mark (components/logo.tsx) and writes
// PNGs to public/icons and app/apple-icon.png. Run again only if the logo changes:
//   node scripts/make-icons.mjs
// Uses the Chromium that Playwright drives; no image libraries needed.
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const CREAM = "#fdf9f0";
const INK = "#141414";
const LIME = "#c7ff69";

// The "E": three answer bars, the middle one ending in a lime dot, on a 40-unit grid.
const glyph = `
  <rect x="10" y="10" width="20" height="5" rx="2.5" fill="${INK}"/>
  <rect x="10" y="17.5" width="12" height="5" rx="2.5" fill="${INK}"/>
  <circle cx="27.5" cy="20" r="3.5" fill="${LIME}" stroke="${INK}" stroke-width="1.6"/>
  <rect x="10" y="25" width="20" height="5" rx="2.5" fill="${INK}"/>`;

// scale < 1 shrinks the glyph about the centre (maskable icons keep it inside the safe circle).
const svg = ({ rounded, scale }) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="100%" height="100%">
  <rect width="40" height="40" ${rounded ? 'rx="11"' : ""} fill="${CREAM}"/>
  <g transform="translate(20 20) scale(${scale}) translate(-20 -20)">${glyph}</g></svg>`;

const ICONS = [
  // Shown as-is (browser tabs, desktop installs): the rounded tile, transparent corners.
  { file: "public/icons/icon-192.png", size: 192, rounded: true, scale: 1 },
  { file: "public/icons/icon-512.png", size: 512, rounded: true, scale: 1 },
  // Android cuts these to its own shape: full-bleed cream, the glyph already sits inside the 80% safe circle.
  { file: "public/icons/maskable-192.png", size: 192, rounded: false, scale: 1 },
  { file: "public/icons/maskable-512.png", size: 512, rounded: false, scale: 1 },
  // iOS rounds the corners itself and dislikes transparency.
  { file: "app/apple-icon.png", size: 180, rounded: false, scale: 1 },
];

const browser = await chromium.launch({ executablePath: process.env.EXAMUTOR_CHROMIUM_PATH || undefined });
for (const icon of ICONS) {
  const page = await browser.newPage({ viewport: { width: icon.size, height: icon.size }, deviceScaleFactor: 1 });
  await page.setContent(`<html><body style="margin:0;background:transparent">${svg(icon)}</body></html>`);
  mkdirSync(dirname(join(web, icon.file)), { recursive: true });
  await page.screenshot({ path: join(web, icon.file), omitBackground: true });
  await page.close();
  console.log("wrote", icon.file);
}
await browser.close();
