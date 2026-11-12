// Screenshots every preview written by backend/scripts/preview_emails.py at phone and laptop
// width. Usage: node scripts/email/shoot.mjs <preview-dir> [out-dir]
import { readdirSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const dir = process.argv[2];
const out = process.argv[3] ?? `${dir}/shots`;
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const sizes = { phone: { width: 390, height: 800 }, laptop: { width: 900, height: 900 } };
for (const [label, viewport] of Object.entries(sizes)) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  for (const f of readdirSync(dir).filter((x) => x.endsWith(".html") && x !== "index.html")) {
    await page.goto(`file://${dir}/${f}`);
    await page.screenshot({ path: `${out}/${label}-${f.replace(".html", "")}.png`, fullPage: true });
  }
  await ctx.close();
}
await browser.close();
