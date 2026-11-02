import { defineConfig, devices } from "@playwright/test";

// Browser checks against a running API (seeded by backend/scripts/seed_e2e.py) and a built web
// app. Phone-sized, because the app is phone-first. In CI the browser comes from
// `playwright install`; set EXAMUTOR_CHROMIUM_PATH to use one that is already installed.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  projects: [
    { name: "setup", testMatch: /auth\.setup\.ts/ },
    {
      name: "app",
      dependencies: ["setup"],
      testIgnore: /auth\.setup\.ts/,
      use: { storageState: "e2e/.auth/state.json" },
    },
  ],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    ...devices["Pixel 5"],
    launchOptions: process.env.EXAMUTOR_CHROMIUM_PATH
      ? { executablePath: process.env.EXAMUTOR_CHROMIUM_PATH, args: ["--no-sandbox"] }
      : {},
    // Entrance animations fade text in; axe would read the half-faded colours as low contrast.
    reducedMotion: "reduce",
    trace: "retain-on-failure",
  },
  webServer: {
    command: "npm run start",
    url: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
