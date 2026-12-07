import { expect, test, type Page } from "@playwright/test";
import { accessible, openStudent } from "./helpers";

// WS1: the same pages in Arabic, right to left. The language comes from the rasikh_locale cookie
// (set by the language switch, or by the server from the account on sign-in). Screenshots at a
// phone, a tablet and a desktop width go to test-results/rtl/ for a person to look over.

const WIDTHS = [
  { name: "phone", width: 393, height: 851 },
  { name: "tablet", width: 820, height: 1180 },
  { name: "desktop", width: 1440, height: 900 },
];

async function arabic(page: Page) {
  const base = new URL(process.env.E2E_BASE_URL ?? "http://localhost:3000");
  await page.context().addCookies([{ name: "rasikh_locale", value: "ar", domain: base.hostname, path: "/" }]);
}

/** Right to left, in Arabic, and nothing pushes the page sideways at any width. */
async function checkLayout(page: Page, shot: string) {
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.locator("html")).toHaveAttribute("lang", "ar");
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w.width, height: w.height });
    await page.waitForTimeout(150);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, `${shot} at ${w.name} width scrolls sideways`).toBeLessThanOrEqual(1);
    await page.screenshot({ path: `test-results/rtl/${shot}-${w.name}.png`, fullPage: true });
  }
  await page.setViewportSize({ width: WIDTHS[0].width, height: WIDTHS[0].height });
}

test.describe("Arabic, signed out", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("sign-in and sign-up read right to left in Arabic", async ({ page }) => {
    await arabic(page);
    await page.goto("/sign-in");
    await expect(page.getByRole("heading", { name: "تسجيل الدخول" })).toBeVisible();
    await expect(page.getByLabel("البريد الإلكتروني")).toBeVisible();
    await checkLayout(page, "sign-in");
    await accessible(page, "sign-in (ar)");
    await page.goto("/sign-up");
    await expect(page.getByRole("button", { name: /أريد أن أدرس/ })).toBeVisible();
    await checkLayout(page, "sign-up");
    await accessible(page, "sign-up (ar)");
  });

  test("the language button on sign-in switches to Arabic and back", async ({ page }) => {
    await page.goto("/sign-in");
    await expect(page.locator("html")).toHaveAttribute("dir", "ltr");
    await page.getByRole("button", { name: "العربية" }).click();
    await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
    await expect(page.getByRole("heading", { name: "تسجيل الدخول" })).toBeVisible();
    await page.getByRole("button", { name: "English" }).click();
    await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  });
});

test("the student area and a practice question in Arabic", async ({ page }) => {
  const student = await openStudent(page);
  await arabic(page);
  await page.goto(student);
  await expect(page.getByRole("navigation", { name: "الأقسام" })).toBeVisible();
  await checkLayout(page, "student-home");
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Linear equations in one variable/ }).first().click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("السؤال 1")).toBeVisible();
  await checkLayout(page, "practice-question");
  await accessible(page, "practice question (ar)");
  await page.getByRole("radio").first().click();
  await page.getByRole("button", { name: "تحقّق من الإجابة" }).click();
  await expect(page.getByRole("status")).toBeVisible();
  await checkLayout(page, "practice-feedback");
});

test("the account menu saves Arabic on the account, and English again", async ({ page }) => {
  await openStudent(page);
  await page.locator("summary").filter({ hasText: /./ }).first().click();
  await page.getByRole("button", { name: "العربية" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  expect((await (await page.request.get("/api/v1/me")).json()).locale).toBe("ar");
  await page.locator("summary").first().click();
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "ltr");
  expect((await (await page.request.get("/api/v1/me")).json()).locale).toBe("en");
});

// WS1b: the rest of the app and the public pages' interface, in Arabic. Each page's main heading
// is Arabic, it reads right to left, and nothing scrolls sideways at phone, tablet or desktop width.
const ARABIC = /[؀-ۿ]/;

async function arabicPage(page: Page, path: string, shot: string) {
  await page.goto(path);
  await expect(page.locator("h1").first()).toHaveText(ARABIC);
  await checkLayout(page, shot);
}

test.describe("Arabic public pages", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("packages, contact, legal, guides and a missing page", async ({ page }) => {
    await arabic(page);
    for (const [path, shot] of [["/packages", "packages"], ["/contact", "contact"], ["/legal", "legal"], ["/blog", "guides"], ["/no-such-page", "not-found"]]) {
      await arabicPage(page, path, shot);
    }
    await expect(page.getByRole("contentinfo").getByText("شروط الخدمة")).toBeVisible();
  });
});

test("the rest of the student area in Arabic", async ({ page }) => {
  const student = await openStudent(page);
  await arabic(page);
  for (const [path, shot] of [
    [`${student}/mock`, "mocks"], [`${student}/lessons`, "lessons"], [`${student}/cards`, "cards"],
    [`${student}/traps`, "traps"], [`${student}/plan`, "plan"], ["/app", "family"],
    ["/app/account", "account"], ["/app/privacy", "privacy"], ["/app/packages", "account-packages"],
  ]) {
    await arabicPage(page, path, shot);
  }
  await accessible(page, "account packages (ar)");
});
