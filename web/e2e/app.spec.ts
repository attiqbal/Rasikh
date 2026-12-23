import { expect, test } from "@playwright/test";
import { accessible, answerQuestion, openStudent } from "./helpers";

test("student page and skill map", async ({ page }) => {
  await openStudent(page);
  await expect(page.getByText("Work on this next")).toBeVisible();
  await accessible(page, "student page");
  await page.getByRole("link", { name: "Open skill map" }).click();
  await expect(page.getByText("Practise this next")).toBeVisible();
  await accessible(page, "skill map");
});

test("four tabs and one-tap doors reach every part of a student's area", async ({ page }) => {
  const student = await openStudent(page);
  const tabs = page.getByRole("navigation", { name: "Tabs" });
  await expect(tabs.getByRole("link")).toHaveCount(4);
  await expect(tabs.getByRole("link", { name: "Home" })).toHaveAttribute("aria-current", "page");

  await tabs.getByRole("link", { name: "Practice" }).click();
  await page.waitForURL(`**${student}/practice`);
  await expect(page.getByRole("heading", { name: "Quick set" })).toBeVisible();
  await accessible(page, "practice hub");
  await page.getByRole("navigation", { name: "Practice tools" }).getByRole("link", { name: /Flashcards/ }).click();
  await expect(page.getByRole("heading", { name: "Flashcards" })).toBeVisible();
  // One level down, the title carries the way back.
  await page.getByRole("link", { name: "Back to Practice" }).click();
  await page.waitForURL(`**${student}/practice`);

  await tabs.getByRole("link", { name: "Learn" }).click();
  await page.waitForURL(`**${student}/lessons`);
  await page.getByRole("link", { name: /Trap guide/ }).click();
  await expect(page.getByRole("heading", { name: "Trap guide" })).toBeVisible();
  // The trap guide has no student in its address, but the tabs still lead back to theirs.
  await expect(tabs.getByRole("link", { name: "Mock" })).toHaveAttribute("href", `${student}/mock`);

  await tabs.getByRole("link", { name: "Mock" }).click();
  await expect(page.getByRole("button", { name: "Start a mock exam" })).toBeVisible();
  await accessible(page, "mock hub");

  // The study plan opens from the account menu (and from Home), under the Home tab.
  await page.locator("summary", { hasText: "Sam" }).click();
  await page.getByRole("link", { name: "Study plan" }).click();
  await page.waitForURL(`**${student}/plan`);
  await expect(tabs.getByRole("link", { name: "Home" })).toHaveAttribute("aria-current", "page");
  await accessible(page, "plan");
});

test.describe("signed out", () => {
  // A visitor who has never signed in (a signed-in one is sent from the home page to the app).
  test.use({ storageState: { cookies: [], origins: [] } });

  test("the front page is for schools, in Arabic too, and exam preparation is one link away", async ({ page, context }) => {
    for (const path of ["/", "/help", "/contact", "/legal"]) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await expect(page.getByRole("contentinfo")).toBeVisible();
      await accessible(page, path);
    }
    await page.goto("/");
    await expect(page).toHaveTitle(/^Rasikh راسخ/);
    await expect(page.getByRole("main").getByRole("link", { name: "Pupils: sign in" })).toHaveAttribute("href", "/pupil-sign-in");
    await expect(page.getByRole("main")).not.toContainText(/SAT|GMAT|Examutor/);
    await page.getByRole("contentinfo").getByRole("link", { name: /Exam preparation/ }).click();
    await page.waitForURL("**/exam-prep");
    await context.addCookies([{ name: "rasikh_locale", value: "ar", url: page.url() }]);
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("يترسّخ");
    await accessible(page, "home in Arabic");
  });

  test("signed-out pages have the site menu and footer", async ({ page }) => {
    for (const [path, heading] of [
      ["/exam-prep", /Test\. Learn/],
      ["/courses/sat", /Digital/],
      ["/how-it-works", /Test\. Learn/],
      ["/packages", /Packages/],
      ["/about", /late-night/i],
    ] as const) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
      await expect(page.getByRole("contentinfo")).toBeVisible();
      await accessible(page, path);
    }
    // Phones keep the whole menu in a tab bar, with no hidden menu.
    await page.getByRole("navigation", { name: "Site" }).getByRole("link", { name: "Packages" }).click();
    await page.waitForURL("**/packages");
    await expect(page.getByRole("heading", { name: "Prep" })).toBeVisible();
    // The old address still works.
    await page.goto("/plans");
    await page.waitForURL("**/packages");
  });

  // The Content-Security-Policy is enforced (2026-12-03): the page must load without the browser
  // refusing anything, and a keyboard user's first Tab reaches the skip link.
  test("the security policy is enforced and refuses nothing the site needs", async ({ page }) => {
    await page.addInitScript(() => {
      (window as unknown as { refused: string[] }).refused = [];
      document.addEventListener("securitypolicyviolation", (e) =>
        (window as unknown as { refused: string[] }).refused.push(`${e.violatedDirective} ${e.blockedURI}`));
    });
    const res = await page.goto("/");
    expect(res?.headers()["content-security-policy"]).toContain("default-src 'self'");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.goto("/courses/sat");
    expect(await page.evaluate(() => (window as unknown as { refused: string[] }).refused)).toEqual([]);
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  });

  // Crawlers are never signed in.
  test("crawlers and AI agents get robots.txt, sitemap.xml, llms.txt and page metadata", async ({ page, request }) => {
    const robots = await (await request.get("/robots.txt")).text();
    expect(robots).toContain("Disallow: /app/");
    expect(robots).toContain("Sitemap: ");
    const sitemap = await (await request.get("/sitemap.xml")).text();
    expect(sitemap).toContain("/courses/sat</loc>");
    expect(sitemap).not.toContain("/app/");
    const llms = await request.get("/llms.txt");
    expect(llms.headers()["content-type"]).toContain("text/markdown");
    expect(await llms.text()).toContain("None of them is affiliated with or endorses Rasikh");
    await page.goto("/courses/sat");
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", /\/courses\/sat$/);
    await expect(page.locator('script[type="application/ld+json"]')).toHaveCount(2); // course + breadcrumb
    // The front page is short: no prices or FAQ there; the FAQ lives on How it works.
    await page.goto("/exam-prep");
    await expect(page.locator("#packages, #faq")).toHaveCount(0);
    await page.goto("/how-it-works#faq");
    await expect(page.getByRole("heading", { name: "Good to know" })).toBeVisible();
    await page.goto("/sign-in");
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  });
});

test("a voucher code unlocks a plan, and Admin lists the code as used", async ({ page }) => {
  await page.goto("/packages#code");
  await page.fill("input[name=code]", "e2e-free");
  await page.selectOption("select[name=package]", "sprint");
  await page.getByRole("button", { name: "Use code" }).click();
  await page.waitForURL("**/app/packages?**");
  await page.getByRole("button", { name: "Use code" }).click();
  await expect(page.getByRole("status")).toContainText("Sprint is now on Sam's account");
  await accessible(page, "packages and codes");
  await page.goto("/app/admin");
  await page.getByRole("tab", { name: "Voucher codes" }).click();
  await expect(page.getByText("E2E-FREE")).toBeVisible();
  await accessible(page, "admin codes");
  await page.getByRole("tab", { name: "Packages and prices" }).click();
  await expect(page.getByRole("button", { name: "Save packages" })).toBeVisible();
  await accessible(page, "admin packages");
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

test("hints before answering, then the tutor coaches step by step", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/skills`);
  await page.getByRole("button", { name: /Boundaries.*Practise/ }).click();
  await page.waitForURL("**/app/practice/**");
  // Reading questions have no hints of their own: the skill's written ladder answers instead.
  await page.getByRole("button", { name: "Stuck? Get a hint" }).click();
  const tutor = page.getByRole("region", { name: "Tutor" });
  await expect(tutor.getByText("Hint 1 of 3")).toBeVisible();
  await accessible(page, "hints");
  await answerQuestion(page);
  await page.getByRole("button", { name: "Ask tutor" }).click();
  await tutor.getByRole("button", { name: "Walk me through it" }).click();
  await expect(tutor.getByText(/^Step 1 of \d+:/)).toBeVisible();
  await expect(tutor.getByRole("link", { name: "Open the lesson" })).toBeVisible();
  await accessible(page, "tutor walkthrough");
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
  // Units are collapsed except the next one, so open the lesson by its address, as a link would.
  await page.goto(`${student}/lessons/LESSON-MATH-ALG-01`);
  // The lesson's own step counter (the path tracker above it also shows "x of y" while collapsed).
  await expect(page.getByText(/Linear equations in one variable · \d+ of \d+/)).toBeVisible();
  await accessible(page, "lesson");
  // The tutor chat floats on every page and asks about the lesson in view.
  await page.getByRole("button", { name: "Tutor chat" }).click();
  await page.getByLabel("Your question about this lesson").fill("Why do both sides change?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  // No AI is configured in CI, so the built-in tutor answers from the lesson notes.
  await expect(page.getByText(/says about that:|does not mention that directly|does not cover that yet/)).toBeVisible();
  await accessible(page, "lesson ask");
  await page.getByRole("button", { name: "Close the tutor" }).click();

  const cont = page.getByRole("button", { name: /Continue|Finish lesson/, disabled: false });
  const reveal = page.getByRole("button", { name: /Show (first|next) step/ });
  for (let i = 0; i < 80 && !(await page.getByText("Lesson done").count()); i++) {
    if (await reveal.count()) await reveal.first().click();
    else if (await page.getByRole("button", { name: "Check answer" }).count()) await answerQuestion(page);
    // A new block can replace the one just finished between the check and the click; try again.
    else if (await cont.count()) await cont.first().click({ timeout: 500 }).catch(() => undefined);
    else await page.waitForTimeout(150);
  }
  await expect(page.getByText("Lesson done")).toBeVisible();
});

test("flashcards page", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/cards`);
  await expect(page.getByRole("heading", { name: "Flashcards" })).toBeVisible();
  await expect(page.getByText(/due for review|No decks yet|All caught up/).first()).toBeVisible();
  await accessible(page, "flashcards");
});

test("a lesson's videos show as coming and start their practice set", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/lessons/LESSON-MATH-ALG-01#videos`);
  await expect(page.getByRole("tab", { name: /Videos \(\d+\)/ })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("Video coming").first()).toBeVisible();
  await expect(page.getByText("Check you understood the idea")).toBeVisible();
  await accessible(page, "lesson videos");
  await page.getByRole("button", { name: "Start practice" }).click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("Question 1 of 5")).toBeVisible();
});

// The seeded bank is too small to build a real mock form, so the exam state is served by the
// test. The help endpoint itself is covered by backend/tests/test_exam_help.py.
test("ask the examiner during a mock", async ({ page }) => {
  const now = Date.now();
  const state = {
    id: "e2e-exam", mode: "mock", status: "in_progress", server_now: new Date(now).toISOString(),
    label: "Rasikh simulation; not an official SAT score",
    rules: { exam: "SAT", unit: "Module", calculator_sections: ["math"], finish_note: null, faq: [
      { topic: "questions", q: "Can you help me with a question?", a: "No. Just like on test day, the examiner can't explain, hint at or check any question." },
    ] },
    module: {
      calculator: true,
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
    return r.fulfill({ status: 201, json: { id: "h1", status: "open", redacted: false } });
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

test.describe("sign-up as a visitor", () => {
  // A signed-in person is sent on to the study area, so the choice is only seen signed out.
  test.use({ storageState: { cookies: [], origins: [] } });

test("sign-up asks school or exam first, and the courses page lists the exams", async ({ page }) => {
  await page.goto("/sign-up");
  await expect(page.getByRole("button", { name: /I am preparing for an exam/ })).toBeVisible();
  await accessible(page, "sign-up choice");
  await page.getByRole("button", { name: /I am with a school/ }).click();
  await expect(page.getByText(/Your school then links this email/)).toBeVisible();
  await expect(page.getByLabel(/test|exam|course/i)).toHaveCount(0);
  await page.goto("/sign-up");
  await page.getByRole("button", { name: /My child is preparing/ }).click();
  await expect(page.getByRole("heading", { name: /parent account/i })).toBeVisible();
  await page.goto("/sign-up?as=learner");
  await expect(page.getByLabel("What should we call you?")).toBeVisible();
  await page.goto("/courses");
  await expect(page.getByRole("link", { name: /Digital SAT/ }).first()).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Site" }).getByRole("link", { name: "Courses" })).toHaveAttribute("aria-current", "page");
  await accessible(page, "courses");
});
});

test("the family dashboard shows each child's week, skills and plan", async ({ page }) => {
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your family" })).toBeVisible();
  await expect(page.getByText("This week").first()).toBeVisible();
  await expect(page.getByText("Study plan").filter({ visible: true }).first()).toBeVisible();
  await accessible(page, "family dashboard");
});

// CI builds without a Desmos key, so this is the built-in calculator that covers the backup path.
test("the built-in calculator works in a Math module", async ({ page }) => {
  const now = Date.now();
  const state = {
    id: "e2e-calc", mode: "mock", status: "in_progress", server_now: new Date(now).toISOString(),
    label: "Rasikh simulation; not an official SAT score",
    rules: { exam: "SAT", unit: "Module", calculator_sections: ["math"], finish_note: null, faq: [
      { topic: "questions", q: "Can you help me with a question?", a: "No. Just like on test day, the examiner can't explain, hint at or check any question." },
    ] },
    module: {
      calculator: true,
      section: "math", module_no: 1, started_at: new Date(now).toISOString(),
      deadline_at: new Date(now + 35 * 60_000).toISOString(),
      questions: [{
        position: 1, answer: null, flagged: false, eliminated: [], revision: 0,
        question: { question_id: "q1", answer_type: "multiple_choice", section: "math",
          stem: "If 3x + 2 = 11, what is the value of x?", options: ["2", "3", "4", "5"] },
      }],
    },
  };
  await page.route("**/api/v1/exams/e2e-calc", (r) => r.fulfill({ json: state }));
  await page.goto("/app/exam/e2e-calc");
  await page.getByRole("button", { name: "Calculator" }).click();
  const panel = page.getByRole("region", { name: "Calculator" });
  await expect(panel).toHaveAttribute("data-mode", "local");

  await panel.getByRole("textbox", { name: "Line 1" }).fill("2^10/4");
  await expect(panel.getByText("= 256")).toBeVisible();
  // the keypad types into the line that is being edited
  await panel.getByRole("textbox", { name: "Line 1" }).fill("");
  const pad = panel.getByRole("group", { name: "Keypad" });
  await pad.getByRole("button", { name: "7", exact: true }).click();
  await pad.getByRole("button", { name: "times" }).click();
  await pad.getByRole("button", { name: "6", exact: true }).click();
  await expect(panel.getByText("= 42")).toBeVisible();

  await panel.getByText("+ Add a line").click();
  await panel.getByRole("textbox", { name: "Line 2" }).fill("y = x^2 - 4");
  await panel.getByRole("tab", { name: "Graph" }).click();
  await expect(panel.getByLabel("Points on the graph")).toContainText("(−2, 0)");
  await expect(panel.getByLabel("Points on the graph")).toContainText("(0, −4)");
  await accessible(page, "built-in calculator");

  // closing and reopening keeps the student's lines
  await panel.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "Calculator" }).click();
  await expect(page.getByRole("textbox", { name: "Line 2" })).toHaveValue("y = x^2 - 4");
});

test("a returning visitor who is still signed in is not asked to sign in again", async ({ page }) => {
  // Opening the site goes straight to the study area.
  await page.goto("/");
  await page.waitForURL("**/app**");
  // The sign-in page skips the form and carries on.
  await page.goto("/sign-in");
  await page.waitForURL("**/app**");
  // Other public pages offer the study area instead of Sign in.
  await page.goto("/about");
  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "My study area" })).toBeVisible();
  await expect(header.getByRole("link", { name: "Sign in", exact: true })).toHaveCount(0);
});

// Past mocks on the Mock tab and the pacing breakdown in a report. Both are served by the test
// (the seeded bank is too small for a real mock form); the figures themselves are covered by
// backend/tests/test_mock_pace.py.
test("the mock tab lists finished mocks and a report shows where the time went", async ({ page }) => {
  const student = await openStudent(page);
  const q = (stem: string) => ({ question_id: stem, answer_type: "multiple_choice", section: "math", stem, options: ["2", "3", "4", "5"] });
  const sections = { math: { correct: 1, scored: 2, modules: { "1": { correct: 1, scored: 2, route: null } } } };
  await page.route("**/api/v1/students/*/exams/history?exam=sat", (r) => r.fulfill({ json: {
    trend_version: "mock-pace-v1",
    mocks: [
      { id: "m1", exam: "sat", mode: "practice", finished_at: "2026-11-20T10:00:00+00:00", estimate: null, sections: { math: { correct: 20, scored: 44 } }, correct: 49, scored: 98, percent: 50 },
      { id: "m2", exam: "sat", mode: "mock", finished_at: "2026-11-27T10:00:00+00:00", estimate: null, sections: { math: { correct: 30, scored: 44 } }, correct: 61, scored: 98, percent: 62 },
    ],
  } }));
  await page.route("**/api/v1/exams/m2/report", (r) => r.fulfill({ json: {
    id: "m2", mode: "mock", label: "Rasikh simulation; not an official SAT score", estimate: null,
    score_method_version: "raw-counts-v1", routing_policy_version: "routing-v1-fraction",
    counts: { sections, domains: {}, skills: { "MATH-ALG-01": { correct: 1, scored: 2 } } },
    pacing: { pace_version: "mock-pace-v1", timed: 2, sections: { math: {
      target_seconds: 95, questions: 2, timed: 2, median_seconds: 105, rushed_misses: 1, slow_misses: 0, slow_correct: 1 } } },
    review: [
      { section: "math", module_no: 1, position: 1, counted: true, your_answer: "A", correct: false, seconds: 12, pace: "rushed",
        question: q("If 3x + 2 = 11, what is the value of x?"), feedback: { correct_answer: "B", explanation: "Subtract 2, then divide by 3." } },
      { section: "math", module_no: 1, position: 2, counted: true, your_answer: "C", correct: true, seconds: 198, pace: "slow",
        question: q("If 2x = 8, what is the value of x?"), feedback: { correct_answer: "C", explanation: "Divide by 2." } },
    ],
  } }));

  await page.goto(`${student}/mock`);
  const trend = page.getByRole("heading", { name: "Your mocks so far" });
  await expect(trend).toBeVisible();
  await expect(page.getByText("61 of 98 right (62%)")).toBeVisible();
  await expect(page.getByText("up 12 percentage points")).toBeVisible();
  await expect(page.getByText("Your starting point")).toBeVisible();
  await expect(page.getByText(/Take the official practice tests from the College Board/)).toBeVisible();
  await accessible(page, "mock hub with trend");

  await page.getByRole("link", { name: /Mock 2 ·/ }).click();
  await page.waitForURL("**/app/exam/m2/report");
  await expect(page.getByRole("heading", { name: "Where your time went" })).toBeVisible();
  await expect(page.getByText("You: 1 min 45 s a question · Test allows: 1 min 35 s")).toBeVisible();
  await expect(page.getByText(/^1 miss came from answers given in a hurry/)).toBeVisible();
  await expect(page.getByText("Time: 12 s · Rushed")).toBeVisible();
  await page.getByRole("button", { name: "Show all" }).click();
  await expect(page.getByText("Time: 3 min 18 s · Slow")).toBeVisible();
  await accessible(page, "mock report with pacing");
});

test("why examutor page answers common complaints and says what is missing", async ({ page }) => {
  await page.goto("/why-examutor");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Fixing what students");
  await expect(page.getByText("Nothing renews by itself", { exact: false })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What we do not have yet" })).toBeVisible();
  await accessible(page, "why examutor");
});

// The set builder: skill, level and number of questions. The seeded bank has no harder
// questions, so the set is topped up from the other levels and says so.
test("build a practice set by skill and level", async ({ page }) => {
  const student = await openStudent(page);
  await page.goto(`${student}/practice`);
  await expect(page.getByRole("heading", { name: "Quick set" })).toBeVisible();
  await page.getByRole("combobox", { name: "Section", exact: true }).selectOption("math");
  const skill = page.getByRole("combobox", { name: "Skill", exact: true });
  await expect(skill.locator("option")).not.toHaveCount(1); // the skill list has loaded
  await skill.selectOption({ index: 1 });
  await page.getByRole("combobox", { name: "Level", exact: true }).selectOption("hard");
  await page.getByRole("combobox", { name: "Questions", exact: true }).selectOption("5");
  await accessible(page, "set builder");
  await page.getByRole("button", { name: "Start timed practice" }).click();
  await page.waitForURL("**/app/practice/**");
  await expect(page.getByText("Question 1 of 5")).toBeVisible();
  await expect(page.getByText(/· Harder$/)).toBeVisible();
  await expect(page.getByText(/There are no harder questions left for this choice/)).toBeVisible();
});
