import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const EMAIL = "e2e@example.com";
export const PASSWORD = "correct horse battery staple 42"; // seeded by backend/scripts/seed_e2e.py

/**
 * Fails on anything an automated check calls serious or critical. It cannot prove a page is
 * accessible, only catch the common failures (contrast, missing names, bad roles).
 */
export async function accessible(page: Page, name: string) {
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  const bad = result.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  if (process.env.AXE_DEBUG) for (const v of bad) for (const n of v.nodes.slice(0, 4)) console.log("AXE", name, v.id, n.target.join(" "), n.html.slice(0, 200));
  expect(bad.map((v) => `${name}: ${v.id} (${v.nodes.length}) ${v.help}`)).toEqual([]);
}

/** From a signed-in session, opens the seeded student's page and returns its path. */
export async function openStudent(page: Page): Promise<string> {
  await page.goto("/app");
  await page.click('a:has-text("Open")');
  await page.waitForURL("**/app/s/*");
  return new URL(page.url()).pathname;
}

/**
 * Picks the first choice (or types a number) and presses Check answer. Practice order is random
 * and the seeded maths skill has grid-in (typed) questions too, so handle both.
 */
export async function answerQuestion(page: Page, check = "Check answer") {
  const radio = page.getByRole("radio").first();
  const spr = page.locator("input[inputmode=decimal]");
  await expect(radio.or(spr)).toBeVisible();
  if (await radio.count()) await radio.click();
  else await spr.fill("1");
  await page.getByRole("button", { name: check }).click();
  await expect(page.getByRole("status")).toBeVisible();
}
