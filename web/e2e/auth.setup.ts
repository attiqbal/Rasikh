import { expect, test as setup } from "@playwright/test";
import { accessible, EMAIL, PASSWORD } from "./helpers";

// Signs in once and shares the session with the other tests (sign-in is rate limited).
setup("sign in", async ({ page }) => {
  await page.goto("/sign-in");
  await accessible(page, "sign-in");
  await page.fill("input[type=email]", EMAIL);
  await page.fill("input[type=password]", PASSWORD);
  await page.click('button:has-text("Sign in")');
  await page.waitForURL("**/app");
  await expect(page.getByRole("link", { name: /Open/ }).first()).toBeVisible();
  await accessible(page, "dashboard");
  await page.context().storageState({ path: "e2e/.auth/state.json" });
});
