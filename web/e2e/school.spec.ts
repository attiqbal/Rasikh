import fs from "node:fs";
import { expect, test, type Page } from "@playwright/test";
import { accessible } from "./helpers";

// A school day in a real browser: a teacher, a school leader, a parent and pupils of the demo
// school (backend/scripts/seed_demo_school.py, invented people only). The other files here
// cover exam prep and the public pages; these cover what a school actually uses.
//
// The seed writes its sign-ins to backend/var/demo-school.json. Without that file (an API
// seeded with seed_e2e alone) these tests skip rather than fail.
const FILE = process.env.E2E_DEMO_SCHOOL ?? "../backend/var/demo-school.json";

type Pupil = { name: string; username: string; secret: string };
type Demo = {
  password: string;
  staff: Record<string, string>;
  org: string;
  classes: Record<string, { id: string; grade: number; pupils: Pupil[] }>;
};
const demo: Demo | null = fs.existsSync(FILE) ? (JSON.parse(fs.readFileSync(FILE, "utf8")) as Demo) : null;

test.skip(!demo, `no demo school: run "uv run python -m scripts.seed_demo_school" in backend/`);
// Each journey is a different person, so each signs in for itself.
test.use({ storageState: { cookies: [], origins: [] } });

/** Calls the API refused or failed while the page was open (a page that works makes none). */
function failedCalls(page: Page): string[] {
  const bad: string[] = [];
  page.on("response", (r) => {
    if (r.status() >= 400 && r.url().includes("/api/")) bad.push(`${r.status()} ${new URL(r.url()).pathname}`);
  });
  return bad;
}

async function staffSignIn(page: Page, who: string) {
  await page.goto("/sign-in");
  await page.fill("input[type=email]", demo!.staff[who]);
  await page.fill("input[type=password]", demo!.password);
  await page.click('button:has-text("Sign in")');
  await page.waitForURL("**/app**");
}

async function pupilSignIn(page: Page, pupil: Pupil) {
  await page.goto("/pupil-sign-in");
  await page.getByLabel("Username").fill(pupil.username);
  await page.getByLabel("Secret", { exact: true }).fill(pupil.secret);
  await page.click('button:has-text("Sign in")');
  await page.waitForURL("**/app/pupil");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(pupil.name);
}

test("a teacher sees the day, the class and its marks, with people shown by name", async ({ page }) => {
  const bad = failedCalls(page);
  const cls = demo!.classes["5A"];
  await staffSignIn(page, "maths");

  await page.goto("/app/today");
  await expect(page.getByText("What matters today")).toBeVisible();
  await expect(page.getByRole("link", { name: /5A/ }).first()).toBeVisible();
  await accessible(page, "teacher today");

  await page.goto(`/app/school/class/${cls.id}`);
  await expect(page.getByRole("heading", { level: 1, name: "5A" })).toBeVisible();
  await expect(page.getByText(`${cls.pupils.length} pupils`)).toBeVisible();
  await accessible(page, "class overview");

  await page.getByRole("link", { name: "Pupils", exact: true }).click();
  await expect(page.getByRole("heading", { name: `Pupils (${cls.pupils.length})` })).toBeVisible();
  await expect(page.getByText(cls.pupils[0].name).first()).toBeVisible();
  // Colleagues are listed by the name the school gave them, never by their email address.
  await expect(page.getByRole("heading", { name: "Teachers" })).toBeVisible();
  await expect(page.locator("main")).not.toContainText("@demo.example.com");
  await accessible(page, "class pupils");

  await page.getByRole("link", { name: "Grades", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Gradebook" })).toBeVisible();
  await expect(page.getByText("Pupils are listed by name, not ranked.")).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Fractions at home" })).toBeVisible();
  await accessible(page, "gradebook");

  expect(bad).toEqual([]);
});

test("a school leader sees every stage and who looks after pupils' safety", async ({ page }) => {
  const bad = failedCalls(page);
  await staffSignIn(page, "leader");

  await page.goto("/app/today");
  await expect(page.getByRole("link", { name: /11A/ })).toBeVisible();
  // Kindergarten is "KG" on screen, never "Grade 0".
  await expect(page.getByRole("link", { name: /KG2/ })).toContainText("KG");
  await expect(page.locator("main")).not.toContainText("Grade 0");
  await accessible(page, "leader today");

  await page.goto(`/app/school/protection/${demo!.org}`);
  await expect(page.getByRole("heading", { level: 2, name: "Student protection officers" })).toBeVisible();
  await expect(page.getByText("Protection officer", { exact: false }).first()).toBeVisible();
  await expect(page.getByText("999").first()).toBeVisible();
  await accessible(page, "student protection");

  expect(bad).toEqual([]);
});

test("a parent reads the school's notice and the teacher's message", async ({ page }) => {
  const bad = failedCalls(page);
  await staffSignIn(page, "parent");

  await page.goto("/app/notices");
  await expect(page.getByRole("heading", { name: "School notices" })).toBeVisible();
  await expect(page.getByText("Winter reading week").first()).toBeVisible();
  await accessible(page, "parent notices");

  await page.goto("/app/messages");
  await expect(page.getByText("Fractions homework")).toBeVisible();
  // The teacher is shown by name; a parent never sees a staff email address here.
  await expect(page.locator("main")).not.toContainText("@demo.example.com");
  await accessible(page, "parent messages");

  expect(bad).toEqual([]);
});

test("a pupil sees what is due first, practises, and is asked before finishing", async ({ page }) => {
  const bad = failedCalls(page);
  // The last pupil in the class: the seed leaves their practice untouched.
  const pupil = demo!.classes["5A"].pupils.at(-1)!;
  await pupilSignIn(page, pupil);

  // What is open and what is due come before the study aids.
  const main = page.locator("main");
  await expect(main.getByRole("button", { name: "Start", exact: true }).first()).toBeVisible();
  await expect(main.getByRole("heading", { name: "My study" })).toBeVisible();
  const order = await main.getByRole("heading").allInnerTexts();
  const at = (name: string) => order.findIndex((h) => h.trim() === name);
  expect(at("Open now")).toBeGreaterThanOrEqual(0);
  expect(at("Assignments")).toBeGreaterThan(at("Open now"));
  expect(at("My study")).toBeGreaterThan(at("Assignments"));
  await accessible(page, "pupil home");

  await page.getByRole("button", { name: "Start", exact: true }).first().click();
  await page.waitForURL("**/app/pupil/sitting/*");
  await expect(page.getByRole("heading", { level: 1, name: "Practice" })).toBeVisible();

  // Answer the first question, whichever kind it is.
  const first = page.getByRole("listitem").first();
  const typed = first.locator("input[inputmode=decimal]");
  const choice = first.locator("fieldset button").first();
  await expect(typed.or(choice).first()).toBeVisible();
  if (await typed.count()) {
    await typed.fill("1");
    await first.getByRole("button", { name: "Save answer" }).click();
  } else {
    await choice.click();
  }
  await expect(first.getByRole("status")).toBeVisible();
  await accessible(page, "practice question");

  // One tap no longer ends it: the pupil is asked, and can change their mind.
  await page.getByRole("button", { name: "Finish practice" }).click();
  await expect(page.getByText("Finish practice now?")).toBeVisible();
  await page.getByRole("button", { name: "Keep going" }).click();
  await expect(page.getByText("Finish practice now?")).toBeHidden();
  await page.getByRole("button", { name: "Finish practice" }).click();
  await page.getByRole("button", { name: "Yes, finish" }).click();

  // The end screen says how it went and shows only what was answered.
  await expect(page.getByRole("heading", { name: "Practice finished" })).toBeVisible();
  await expect(page.getByText(/You got [01] of 1 right/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "What you answered" })).toBeVisible();
  await expect(page.locator("main ol > li")).toHaveCount(1);
  await accessible(page, "practice finished");

  expect(bad).toEqual([]);
});

test("an older pupil's home offers pathways and asks for nothing it cannot have", async ({ page }) => {
  const bad = failedCalls(page);
  await pupilSignIn(page, demo!.classes["11A"].pupils[0]);
  await expect(page.getByRole("link", { name: "After school: readiness and pathways" })).toBeVisible();
  // The portfolio is for the younger grades, so the page does not even ask for one.
  await expect(page.getByRole("link", { name: "My portfolio" })).toHaveCount(0);
  await expect(page.locator("main").getByRole("heading", { name: "Assignments" })).toBeVisible();
  await page.waitForLoadState("networkidle");
  await accessible(page, "older pupil home");
  expect(bad).toEqual([]);
});
