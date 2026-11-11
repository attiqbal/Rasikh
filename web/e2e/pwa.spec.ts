import { expect, test } from "@playwright/test";
import { accessible, openStudent } from "./helpers";

// Installable app (docs/product/PWA.md): the manifest, the service worker's offline fallback, and
// flashcards that keep working with no signal and send their reviews once back online.

test("manifest and icons make the app installable", async ({ request }) => {
  const m = await (await request.get("/manifest.webmanifest")).json();
  expect(m).toMatchObject({ display: "standalone", start_url: "/app?source=pwa", theme_color: "#141414" });
  const purposes = m.icons.map((i: { purpose: string; sizes: string }) => `${i.purpose} ${i.sizes}`);
  expect(purposes).toEqual(expect.arrayContaining(["any 512x512", "maskable 512x512", "any 192x192"]));
  for (const i of m.icons) expect((await request.get(i.src)).ok()).toBe(true);
  expect((await request.get("/apple-icon.png")).headers()["content-type"]).toContain("image/png");
  expect((await request.get("/sw.js")).headers()["cache-control"]).toContain("no-cache");
});

test("offline: pages fall back to the offline page, flashcards still work and sync later", async ({ page, context }) => {
  const studentPath = await openStudent(page);
  const student = studentPath.split("/").pop()!;

  // Miss a few questions through the API so there are cards due.
  const csrf = await page.evaluate(() => localStorage.getItem("examutor.csrf") ?? "");
  const headers = { "X-CSRF-Token": csrf, "Idempotency-Key": `pwa-${Date.now()}` };
  const set = await (await page.request.post(`/api/v1/students/${student}/practice-sets`, {
    headers, data: { section: "reading_writing", count: 5 },
  })).json();
  for (let p = 1; p <= 5; p++) {
    await page.request.put(`/api/v1/practice-sets/${set.id}/items/${p}`, { headers: { "X-CSRF-Token": csrf }, data: { answer: "A" } });
  }

  // Online visit: saves the due cards on the device; the service worker takes control.
  await page.goto(`${studentPath}/cards/misses`);
  await expect(page.getByRole("button", { name: "Show answer" })).toBeVisible();
  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload();
  await expect.poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true);
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem("examutor.offline.deck") ?? "{}").cards?.length ?? 0)).toBeGreaterThan(0);

  // Offline: any page shows the offline page at its own address.
  await context.setOffline(true);
  await page.goto(`${studentPath}/practice`);
  await expect(page.getByRole("heading", { name: "You are offline" })).toBeVisible();
  await expect(page.getByText("The clock keeps running on our server")).toBeVisible();
  await accessible(page, "offline");

  // Review a card offline: it is queued on the device, not lost.
  await page.getByRole("button", { name: /Flashcards/ }).click();
  await page.getByRole("button", { name: "Show answer" }).click();
  await page.getByRole("button", { name: "I knew it" }).click();
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem("examutor.offline.reviews") ?? "[]").length)).toBe(1);

  // The built-in calculator and formula sheet need no network.
  await page.getByRole("button", { name: /Calculator and graphs/ }).click();
  await expect(page.getByRole("region", { name: /calculator/i }).or(page.locator("input").first())).toBeVisible();
  await page.getByRole("button", { name: /Formula sheet/ }).click();
  await expect(page.getByRole("region", { name: "Formula reference" })).toBeVisible();

  // Back online: the queued review is sent, and the API was never cached.
  await context.setOffline(false);
  await expect(page.getByRole("heading", { name: "Back online" })).toBeVisible();
  await expect.poll(() => page.evaluate(() => localStorage.getItem("examutor.offline.reviews"))).toBeNull();
  const cached = await page.evaluate(async () => {
    const urls: string[] = [];
    for (const name of await caches.keys()) for (const r of await (await caches.open(name)).keys()) urls.push(new URL(r.url).pathname);
    return urls;
  });
  expect(cached.some((u) => u.startsWith("/api/"))).toBe(false);
  expect(cached.filter((u) => !u.startsWith("/_next/static/") && !u.startsWith("/icons/"))).toEqual(["/offline"]);
});

test.describe("on an iPhone", () => {
  test.use({
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
  });
  test("the account menu explains Add to Home Screen", async ({ page }) => {
    await page.goto("/app");
    await page.locator("header summary").click();
    await page.getByRole("button", { name: /Install the app/ }).click();
    const dialog = page.getByRole("dialog", { name: "Install Examutor" });
    await expect(dialog).toBeVisible();
    await expect(dialog.getByText("Add to Home Screen")).toBeVisible();
    await accessible(page, "install guide");
    await dialog.getByRole("button", { name: "Close" }).click();
    await expect(dialog).toBeHidden();
  });
});
