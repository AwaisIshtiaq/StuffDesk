import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  // Tests live in stuffdesk-web/e2e/.
  testDir: './e2e',

  // Sequential execution — tests share the Administrator login through
  // a single browser context; parallel workers would race on session
  // cookies. Can be raised after the suite is proven stable.
  fullyParallel: false,
  workers: 1,

  // Prevent `.only` from sneaking into a commit and silently
  // skipping the rest of the suite.
  forbidOnly: !!process.env.CI,

  // Retry flaky infrastructure on CI only.
  retries: process.env.CI ? 2 : 0,

  // Human-readable list + static HTML report.
  reporter: [['list'], ['html', { open: 'never' }]],

  use: {
    baseURL: 'http://localhost:3000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  // Reuse the already-running `pnpm start` on port 3000 if present;
  // otherwise Playwright starts it (requires .next/ to exist).
  webServer: {
    command: 'pnpm start',
    url: 'http://localhost:3000',
    reuseExistingServer: true,
    timeout: 30_000,
  },
});