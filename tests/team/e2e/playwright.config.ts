import { defineConfig, devices } from '@playwright/test'

// Before running: the API must be up on port 8000 with the demo data seeded.
// The web interface is started by Playwright if it is not already running.
export default defineConfig({
  testDir: '.',
  // One test at a time: all tests share one database.
  workers: 1,
  // No retries, so an unreliable result is not hidden.
  retries: 0,
  forbidOnly: !!process.env.CI,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    ...devices['Desktop Chrome'],
    baseURL: 'http://localhost:5173',
    launchOptions: { executablePath: process.env.CHROME_BIN },
    // A screenshot of the final screen of every test, kept as evidence.
    screenshot: 'on',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'npm run dev -- --port 5173 --strictPort',
    cwd: '../../../frontend',
    url: 'http://localhost:5173',
    reuseExistingServer: !process.env.CI,
  },
})
