const path = require('node:path');
const { defineConfig } = require('playwright/test');

const baseURL = process.env.AREA3_BASE_URL || 'http://127.0.0.1:15148';
const proxy = process.env.AREA3_ZAP_PROXY;
const output = path.resolve(
  process.env.AREA3_EVIDENCE || 'docs/team-submission/evidence/security',
);
const loopback = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/;
if (!loopback.test(baseURL) || (proxy && !loopback.test(proxy))) {
  throw new Error('Area 3 tests require local synthetic services on loopback.');
}

module.exports = defineConfig({
  testDir: __dirname,
  workers: 1,
  retries: 0,
  timeout: 45000,
  outputDir: path.join(output, 'test-results'),
  reporter: [
    ['list'],
    ['json', { outputFile: path.join(output, 'playwright-results.json') }],
    ['html', { outputFolder: path.join(output, 'playwright-report'), open: 'never' }],
  ],
  use: {
    baseURL,
    proxy: proxy ? { server: proxy } : undefined,
    viewport: { width: 1280, height: 900 },
    launchOptions: {
      executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome',
      args: proxy ? ['--proxy-bypass-list=<-loopback>'] : [],
    },
  },
});
