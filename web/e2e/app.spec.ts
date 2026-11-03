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

test("finish a lesson and ask the tutor a question", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/lessons`);
  await expect(page.getByRole("heading", { name: "Lessons" })).toBeVisible();
  await accessible(page, "lesson list");
  await page.getByRole("link", { name: /Linear equations in one variable/ }).click();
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
