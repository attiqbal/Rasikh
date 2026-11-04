import { expect, test } from "@playwright/test";
import { accessible, answerQuestion, openStudent } from "./helpers";

test("student page and skill map", async ({ page }) => {
  await openStudent(page);
  await expect(page.getByRole("heading", { name: "Skill map" })).toBeVisible();
  await accessible(page, "student page");
  await page.getByRole("link", { name: "Open skill map" }).click();
  await expect(page.getByText("Practise this next")).toBeVisible();
  await accessible(page, "skill map");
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
  await page.getByRole("button", { name: "Ask a question about this" }).click();
  await page.getByLabel("Your question about this lesson").fill("Why do both sides change?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByText("From this part of the lesson")).toBeVisible();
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
