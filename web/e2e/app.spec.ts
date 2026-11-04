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
  await expect(page.getByRole("heading", { name: "Lessons" })).toBeVisible();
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

// The seeded bank is too small to build a real mock form, so the exam state is served by the
// test. The help endpoint itself is covered by backend/tests/test_exam_help.py.
test("ask the examiner during a mock", async ({ page }) => {
  const now = Date.now();
  const state = {
    id: "e2e-exam", mode: "mock", status: "in_progress", server_now: new Date(now).toISOString(),
    label: "Examutor simulation; not an official SAT score",
    module: {
      section: "math", module_no: 1, started_at: new Date(now).toISOString(),
      deadline_at: new Date(now + 35 * 60_000).toISOString(),
      questions: [{
        position: 1, answer: null, flagged: false, eliminated: [], revision: 0,
        question: { question_id: "q1", answer_type: "multiple_choice", section: "math",
          stem: "If 3x + 2 = 11, what is the value of x?", options: ["2", "3", "4", "5"] },
      }],
    },
  };
  let sent: unknown = null;
  await page.route("**/api/v1/exams/e2e-exam", (r) => r.fulfill({ json: state }));
  await page.route("**/api/v1/exams/e2e-exam/help", (r) => {
    sent = r.request().postDataJSON();
    return r.fulfill({ status: 201, json: { id: "h1", status: "open" } });
  });
  await page.goto("/app/exam/e2e-exam");
  await page.getByRole("button", { name: "Ask examiner" }).click();
  const sheet = page.getByRole("dialog", { name: "Ask examiner" });
  await expect(sheet).toBeVisible();
  await sheet.getByRole("button", { name: "Can you help me with a question?" }).click();
  await expect(sheet.getByText(/can't explain, hint at or check any question/)).toBeVisible();
  await accessible(page, "ask examiner");
  await sheet.getByRole("radio", { name: "Calculator" }).click();
  await sheet.getByLabel("Your message to the examiner").fill("The calculator will not open.");
  await sheet.getByRole("button", { name: "Send to examiner" }).click();
  await expect(sheet.getByText(/^Sent\./)).toBeVisible();
  expect(sent).toEqual({ topic: "calculator", message: "The calculator will not open." });
  await sheet.getByRole("button", { name: "Back to the test", exact: true }).click();
  await expect(sheet).toBeHidden();
  await expect(page.getByRole("timer")).toBeVisible();
});
