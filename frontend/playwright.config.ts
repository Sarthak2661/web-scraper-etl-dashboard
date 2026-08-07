import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: "http://127.0.0.1:3010",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        ...(process.env.CI || process.env.PLAYWRIGHT_BUNDLED_CHROMIUM
          ? {}
          : { channel: "chrome" as const }),
      },
    },
  ],
  webServer: [
    {
      command: "node e2e/mock-api.mjs",
      url: "http://127.0.0.1:9100/health",
      reuseExistingServer: false,
    },
    {
      command: "node e2e/start-frontend.mjs",
      url: "http://127.0.0.1:3010",
      env: {
        SKILLSYNC_API_URL: "http://127.0.0.1:9100",
        SKILLSYNC_PUBLIC_API_DOCS_URL: "https://api.example.test/docs",
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
