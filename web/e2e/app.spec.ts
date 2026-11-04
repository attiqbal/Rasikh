import { expect, test } from "@playwright/test";
import { accessible, answerQuestion, openStudent } from "./helpers";

test("student page and skill map", async ({ page }) => {
  await openStudent(page);
  await expect(page.getByRole("heading", { name: "Everything" })).toBeVisible();
  await accessible(page, "student page");
  await page.getByRole("link", { name: "Open skill map" }).click();
  await expect(page.getByText("Practise this next")).toBeVisible();
  await accessible(page, "skill map");
});

test("the tab bar and sub-menus reach every part of a student's area", async ({ page }) => {
  const student = await openStudent(page);
  const tabs = page.getByRole("navigation", { name: "Tabs" });
  await expect(tabs.getByRole("link", { name: "Today" })).toHaveAttribute("aria-current", "page");

  await tabs.getByRole("link", { name: "Practice" }).click();
  await page.waitForURL(`**${student}/practice`);
  await expect(page.getByRole("heading", { name: "Quick set" })).toBeVisible();
  await accessible(page, "practice hub");
  const sub = page.getByRole("navigation", { name: "Practice" });
  await sub.getByRole("link", { name: "Flashcards" }).click();
  await expect(page.getByRole("heading", { name: "Flashcards" })).toBeVisible();

  await tabs.getByRole("link", { name: "Learn" }).click();
  await page.waitForURL(`**${student}/lessons`);
  await page.getByRole("navigation", { name: "Learn" }).getByRole("link", { name: "Trap guide" }).click();
  await expect(page.getByRole("heading", { name: "Trap guide" })).toBeVisible();
  // The trap guide has no student in its address, but the tabs still lead back to theirs.
  await expect(tabs.getByRole("link", { name: "Mock" })).toHaveAttribute("href", `${student}/mock`);

  await tabs.getByRole("link", { name: "Mock" }).click();
  await expect(page.getByRole("button", { name: "Start a mock exam" })).toBeVisible();
  await accessible(page, "mock hub");

  await tabs.getByRole("link", { name: "Plan" }).click();
  await page.waitForURL(`**${student}/plan`);
  await accessible(page, "plan");
});

test("signed-out pages have the site menu and footer", async ({ page }) => {
  for (const [path, heading] of [
    ["/courses/sat", /Digital/],
    ["/how-it-works", /Test\. Learn/],
    ["/plans", /A course that fits/],
    ["/about", /Built to/],
  ] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
    await expect(page.getByRole("contentinfo")).toBeVisible();
    await accessible(page, path);
  }
  await page.locator("summary[aria-label=Menu]").click();
  await page.getByRole("link", { name: "Plans", exact: true }).first().click();
  await page.waitForURL("**/plans");
});

test("practise a question, answer it and see the explanation", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Linear equations in one variable.*Practise/ }).click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("Question 1 of 10")).toBeVisible();
  await accessible(page, "practice question");
  await answerQuestion(page);
  await accessible(page, "practice feedback");
});

test("a data table shows as a table, not as raw text", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Command of evidence: quantitative.*Practise/ }).click();
  await page.waitForURL("**/app/practice/**");
  const table = page.locator("#tool-stimulus table");
  await expect(table).toBeVisible();
  await expect(table.getByRole("columnheader").first()).toBeVisible();
  expect(await table.getByRole("row").count()).toBeGreaterThan(2);
  await expect(page.locator("#tool-stimulus")).not.toContainText("|");
  // Highlighting still works inside a table cell.
  await page.evaluate(() => {
    const span = document.querySelector<HTMLElement>("#tool-stimulus td [data-start]")!;
    const range = document.createRange();
    range.selectNodeContents(span);
    const sel = window.getSelection()!;
    sel.removeAllRanges();
    sel.addRange(range);
  });
  await page.getByRole("button", { name: "Highlight selection" }).click();
  await expect(page.locator("#tool-stimulus td mark")).toHaveCount(1);
  await accessible(page, "question with a table");
});

test("highlight text, use the line reader and the formula list", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Boundaries.*Practise/ }).click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("Question 1 of 10")).toBeVisible();
  const highlight = page.getByRole("button", { name: "Highlight selection" });
  await expect(highlight).toBeDisabled();
  // Select the first few characters of the question text, as a student would with a long press.
  await page.evaluate(() => {
    const span = document.querySelector<HTMLElement>("#tool-stem [data-start]")!;
    const text = span.firstChild!;
    const range = document.createRange();
    range.setStart(text, 0);
    range.setEnd(text, Math.min(12, text.textContent!.length));
    const sel = window.getSelection()!;
    sel.removeAllRanges();
    sel.addRange(range);
  });
  await expect(highlight).toBeEnabled();
  await highlight.click();
  await expect(page.locator("#tool-stem mark")).toHaveCount(1);
  await accessible(page, "highlighted question");
  await page.reload();
  await expect(page.locator("#tool-stem mark")).toHaveCount(1); // survives a reload
  await page.locator("#tool-stem mark").click(); // tapping a highlight removes it
  await expect(page.locator("#tool-stem mark")).toHaveCount(0);
  const reader = page.getByRole("button", { name: "Line reader" });
  await reader.click();
  await expect(reader).toHaveAttribute("aria-pressed", "true");
  await reader.click();
  await expect(reader).toHaveAttribute("aria-pressed", "false");
  // Math has a formula list; reading and writing does not.
  await expect(page.getByRole("button", { name: "Formulas" })).toHaveCount(0);
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Linear equations in one variable.*Practise/ }).click();
  await page.waitForURL("**/app/practice/**");
  await page.getByRole("button", { name: "Formulas" }).click();
  await expect(page.getByRole("region", { name: "Formula reference" })).toBeVisible();
  await accessible(page, "formula reference");
});

test("finish a lesson and ask the tutor a question", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/lessons`);
  await expect(page.getByRole("heading", { name: "Learn" })).toBeVisible();
  await accessible(page, "lesson list");
  await page.getByRole("link", { name: /Linear equations in one/ }).click();
  await expect(page.getByText(/\d+ of \d+/).first()).toBeVisible();
  await accessible(page, "lesson");
  await page.getByRole("button", { name: "Ask tutor" }).click();
  await page.getByLabel("Your question about this lesson").fill("Why do both sides change?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  // No AI is configured in CI, so the built-in tutor answers from the lesson notes.
  await expect(page.getByText(/says about that:|does not mention that directly|does not cover that yet/)).toBeVisible();
  await accessible(page, "lesson ask");

  const cont = page.getByRole("button", { name: /Continue|Finish lesson/, disabled: false });
  const reveal = page.getByRole("button", { name: /Show (first|next) step/ });
  for (let i = 0; i < 40 && !(await page.getByText("Lesson done").count()); i++) {
    if (await reveal.count()) await reveal.first().click();
    else if (await page.getByRole("button", { name: "Check answer" }).count()) await answerQuestion(page);
    else if (await cont.count()) await cont.click();
    else await page.waitForTimeout(150);
  }
  await expect(page.getByText("Lesson done")).toBeVisible();
});

test("flashcards page", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/cards`);
  await expect(page.getByRole("heading", { name: "Flashcards" })).toBeVisible();
  await expect(page.getByText(/\d+ due|No cards due yet/).first()).toBeVisible();
  await accessible(page, "flashcards");
});

test("a lesson's videos show as coming and start their practice set", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/lessons/LESSON-MATH-ALG-01#videos`);
  await expect(page.getByRole("tab", { name: "Videos (3)" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("Video coming").first()).toBeVisible();
  await accessible(page, "lesson videos");
  await page.getByRole("button", { name: /Check you understood the idea: 5 questions/ }).click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("Question 1 of 5")).toBeVisible();
});
