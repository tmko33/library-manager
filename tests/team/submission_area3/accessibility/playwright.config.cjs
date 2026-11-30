const { defineConfig } = require('@playwright/test');
const { resolve } = require('node:path');

const output = resolve(process.env.SQE_ACCESS_OUTPUT || 'area3-evidence');
const baseURL = process.env.SQE_ACCESS_UI || 'http://127.0.0.1:15146';
if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(baseURL)) {
  throw new Error('Use a loopback frontend with synthetic test data.');
}

module.exports = defineConfig({
  testDir: __dirname,
  workers: 1,
  timeout: 30000,
  outputDir: resolve(output, 'test-results'),
  reporter: [
    ['list'],
    ['json', { outputFile: resolve(output, 'usability.json') }],
    ['html', { outputFolder: resolve(output, 'playwright-report'), open: 'never' }],
  ],
  use: {
    baseURL,
    viewport: { width: 1280, height: 900 },
    launchOptions: { executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome' },
    screenshot: 'only-on-failure',
  },
});
