// Draws the installable-app icons (PWA) from the Rasikh mark (components/logo.tsx) and writes
// PNGs to public/icons and app/apple-icon.png, the email logo and app/favicon.ico. Run again only if the logo changes:
//   node scripts/make-icons.mjs
// Uses the Chromium that Playwright drives; no image libraries needed.
import { chromium } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const CREAM = "#fdf9f0";
const INK = "#141414";
const LIME = "#c7ff69";

// Three bars that widen towards the ground, holding up a lime dot, on a 40-unit grid.
const glyph = `
  <circle cx="20" cy="10.5" r="3.5" fill="${LIME}" stroke="${INK}" stroke-width="1.6"/>
  <rect x="15.5" y="16.5" width="9" height="4.5" rx="2.25" fill="${INK}"/>
  <rect x="12" y="22.5" width="16" height="4.5" rx="2.25" fill="${INK}"/>
  <rect x="8.5" y="28.5" width="23" height="4.5" rx="2.25" fill="${INK}"/>`;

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
  { file: "public/email/logo-mark.png", size: 176, rounded: true, scale: 1 },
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

// favicon.ico: a small directory followed by one PNG per size, which every current browser reads.
const sizes = [16, 32, 48];
const pngs = [];
for (const size of sizes) {
  const page = await browser.newPage({ viewport: { width: size, height: size }, deviceScaleFactor: 1 });
  await page.setContent(`<html><body style="margin:0;background:transparent">${svg({ rounded: true, scale: 1 })}</body></html>`);
  pngs.push(await page.screenshot({ omitBackground: true }));
  await page.close();
}
const head = Buffer.alloc(6 + 16 * sizes.length);
head.writeUInt16LE(1, 2); // an icon, not a cursor
head.writeUInt16LE(sizes.length, 4);
let at = head.length;
sizes.forEach((size, i) => {
  const entry = 6 + 16 * i;
  head.writeUInt8(size, entry);
  head.writeUInt8(size, entry + 1);
  head.writeUInt16LE(1, entry + 4); // colour planes
  head.writeUInt16LE(32, entry + 6); // bits per pixel
  head.writeUInt32LE(pngs[i].length, entry + 8);
  head.writeUInt32LE(at, entry + 12);
  at += pngs[i].length;
});
writeFileSync(join(web, "app/favicon.ico"), Buffer.concat([head, ...pngs]));
console.log("wrote app/favicon.ico");
await browser.close();
