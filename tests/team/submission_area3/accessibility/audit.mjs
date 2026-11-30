import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import lighthouse from 'lighthouse';
import {launch} from 'chrome-launcher';
import {chromium} from '@playwright/test';
import {AxeBuilder} from '@axe-core/playwright';

const ui = process.env.SQE_ACCESS_UI || 'http://127.0.0.1:15146';
const api = process.env.SQE_ACCESS_API || 'http://127.0.0.1:18046';
for (const address of [ui, api]) {
  if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(address)) {
    throw new Error('Set local frontend and API addresses for synthetic data.');
  }
}
const fixture = JSON.parse(await readFile(process.env.SQE_ACCESS_FIXTURE, 'utf8'));
const output = resolve(process.env.SQE_ACCESS_OUTPUT || 'area3-evidence');
const phase = process.env.SQE_ACCESS_PHASE || 'before';
const destination = resolve(output, phase);
await mkdir(destination, {recursive: true});

const screens = [
  {key: 'catalogue', path: '/', heading: 'Catálogo', actor: 'return-late'},
  {key: 'login', path: '/login', heading: 'Ingresar'},
  {key: 'book-detail', path: '/books/' + fixture['borrow-main'].book,
    heading: fixture['borrow-main'].title, actor: 'return-late'},
  {key: 'member-loans', path: '/loans', heading: 'Mis préstamos', actor: 'return-late'},
  {key: 'member-reservations', path: '/reservations', heading: 'Mis reservas', actor: 'personal-member'},
  {key: 'member-account', path: '/account', heading: 'Mi cuenta', actor: 'personal-member'},
  {key: 'staff-loans', path: '/staff/loans', heading: 'Préstamos', email: 'staff@sample.org'},
  {key: 'staff-fines', path: '/staff/fines', heading: 'Multas', email: 'staff@sample.org'},
];
const keys = process.env.SQE_ACCESS_SCREENS?.split(',');
const selected = keys ? keys.map(key => {
  const screen = screens.find(item => item.key === key);
  if (!screen) throw new Error('Unknown screen ' + key);
  return screen;
}) : screens;

const runner = await launch({
  chromePath: process.env.CHROME_BIN || '/usr/bin/google-chrome',
  chromeFlags: ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage'],
});
let browser;
const summaries = [];

async function authenticate(page, email) {
  let token = null;
  if (email) {
    const response = await fetch(api + '/api/v1/auth/login', {
      method: 'POST',
      body: new URLSearchParams({username: email, password: 'test-circulation-123'}),
    });
    if (!response.ok) throw new Error('Synthetic login failed: ' + response.status);
    token = (await response.json()).access_token;
  }
  await page.evaluate(value => {
    if (value) localStorage.setItem('library-manager.token', value);
    else localStorage.removeItem('library-manager.token');
  }, token);
}

try {
  browser = await chromium.connectOverCDP('http://127.0.0.1:' + runner.port);
  const context = browser.contexts()[0];
  const page = context.pages()[0] || await context.newPage();
  await page.setViewportSize({width: 1280, height: 900});
  await page.goto(ui);

  for (const screen of selected) {
    const target = ui + screen.path;
    await authenticate(page, screen.email || fixture[screen.actor]?.email);
    await page.goto(target);
    await page.getByRole('heading', {name: screen.heading, exact: true, level: screen.email ? 2 : 1}).waitFor();
    // The headings can appear before the fixture data arrives. Measure the settled screen.
    if (['member-loans', 'member-reservations'].includes(screen.key)) {
      const record = screen.key === 'member-loans' ? fixture['return-late'] : fixture['personal-member'];
      await page.getByRole('link', {name: record.title, exact: true}).waitFor();
    }
    if (screen.key === 'member-account') {
      await page.getByText(/Préstamo #/).first().waitFor();
    }
    if (screen.key === 'staff-loans' || screen.key === 'staff-fines') {
      await page.getByRole('table').waitFor();
    }

    const axeResult = await new AxeBuilder({page}).analyze();
    await writeFile(resolve(destination, screen.key + '.axe.json'), JSON.stringify(axeResult, null, 2) + '\n');
    await page.screenshot({path: resolve(destination, screen.key + '.png'), fullPage: true});

    const report = await lighthouse(target, {
      port: runner.port,
      output: 'json',
      logLevel: 'error',
      disableStorageReset: true,
      onlyCategories: ['accessibility', 'best-practices', 'seo'],
      maxWaitForLoad: 20000,
    });
    if (!report) throw new Error('No Lighthouse report for ' + target);
    await writeFile(resolve(destination, screen.key + '.lighthouse.json'), report.report + '\n');
    const lhr = report.lhr;
    if (lhr.runtimeError || lhr.finalDisplayedUrl !== target) {
      throw new Error('Invalid Lighthouse navigation for ' + target + ': ' +
        JSON.stringify(lhr.runtimeError || lhr.finalDisplayedUrl));
    }
    const scores = Object.fromEntries(Object.entries(lhr.categories).map(
      ([key, category]) => [key, Math.round(100 * category.score)],
    ));
    const row = {
      screen: screen.key, url: target, scores,
      violations: axeResult.violations.map(item => ({
        rule: item.id, impact: item.impact, affectedNodes: item.nodes.length,
      })),
    };
    summaries.push(row);
    await writeFile(resolve(destination, 'summary.json'), JSON.stringify(summaries, null, 2) + '\n');
    console.log(JSON.stringify(row));
  }
} finally {
  try { await browser?.close(); } finally { await runner.kill(); }
}
