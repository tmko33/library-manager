const { defineConfig } = require('playwright/test');
const path = require('node:path');

const baseURL = process.env.SQE_UI_URL || 'http://127.0.0.1:15139';
if (!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(baseURL)) {
  throw new Error('Use the loopback frontend with synthetic data.');
}
const output = path.resolve(process.env.SQE_BROWSER_EVIDENCE || 'docs/sultan/evidence/browser');

module.exports = defineConfig({
  testDir: __dirname,
  workers: 1,
  retries: 0,
  outputDir: path.join(output, 'test-results'),
  reporter: [
    ['list'],
    ['json', { outputFile: path.join(output, 'results.json') }],
    ['html', { outputFolder: path.join(output, 'playwright-report'), open: 'never' }],
  ],
  use: {
    baseURL,
    viewport: { width: 1280, height: 900 },
    launchOptions: { executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome' },
  },
});
