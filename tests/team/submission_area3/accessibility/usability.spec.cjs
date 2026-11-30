const { expect, test } = require('@playwright/test');
const { readFileSync, writeFileSync } = require('node:fs');
const { resolve } = require('node:path');

const destination = resolve(process.env.SQE_ACCESS_OUTPUT || 'area3-evidence');
const fixtures = JSON.parse(readFileSync(process.env.SQE_ACCESS_FIXTURE, 'utf8'));
const password = 'test-circulation-123';
const activeLoanError = 'The member already has 5 active loans.';

async function saveCapture(page, info, filename) {
  const path = resolve(destination, filename + '.png');
  await page.screenshot({ path, fullPage: true });
  await info.attach(filename, { path, contentType: 'image/png' });
}

function responseFor(page, suffix) {
  return page.waitForResponse(
    response => response.url().endsWith(suffix) && response.request().method() === 'POST',
  );
}

async function typeFocused(page, value) {
  await page.keyboard.press('Control+a');
  await page.keyboard.type(value);
}

async function focusByTab(page, locator) {
  for (let attempts = 0; attempts < 14; attempts++) {
    if (await locator.evaluate(element => element === document.activeElement)) return;
    await page.keyboard.press('Tab');
  }
  await expect(locator).toBeFocused();
}

async function credentials(page, email) {
  await page.getByLabel('Correo electrónico').fill(email);
  await page.getByLabel('Contraseña').fill(password);
  const login = responseFor(page, '/auth/login');
  await page.getByRole('button', { name: 'Entrar' }).click();
  expect((await login).status()).toBe(200);
  await expect(page.getByRole('heading', { name: 'Ingresar', exact: true })).toHaveCount(0);
}

test('U-A keyboard checkout and correction after the active loan limit rejection', async ({ page }, info) => {
  const fixture = fixtures['borrow-limit'];
  const target = '/books/' + fixture.book;
  await page.goto(target);
  const signin = page.getByRole('button', { name: 'Ingresar para pedir' });
  await focusByTab(page, signin);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/\/login$/);

  const email = page.getByLabel('Correo electrónico');
  const secret = page.getByLabel('Contraseña');
  const submit = page.getByRole('button', { name: 'Entrar', exact: true });
  const focusOrder = [];
  await focusByTab(page, email);
  await expect(email).toBeFocused();
  focusOrder.push('Correo electrónico');
  await typeFocused(page, fixture.email);
  await page.keyboard.press('Tab');
  await expect(secret).toBeFocused();
  focusOrder.push('Contraseña');
  await typeFocused(page, password);
  await page.keyboard.press('Tab');
  await expect(submit).toBeFocused();
  focusOrder.push('Entrar');
  await saveCapture(page, info, 'keyboard-form-submit-focus');
  const login = responseFor(page, '/auth/login');
  await page.keyboard.press('Enter');
  expect((await login).status()).toBe(200);
  await expect(page).toHaveURL(new RegExp(target + '$'));

  const borrow = page.getByRole('button', { name: 'Pedir préstamo' });
  await focusByTab(page, borrow);
  await expect(borrow).toBeFocused();
  const refused = responseFor(page, '/api/v1/loans');
  await page.keyboard.press('Enter');
  const rejection = await refused;
  expect(rejection.status()).toBe(422);
  expect((await rejection.json()).code).toBe('loan_limit_reached');
  await expect(page.getByRole('status')).toHaveText(activeLoanError);
  await saveCapture(page, info, 'borrow-limit-rejection');

  // The form submits a title ID; the failed rule is the member's active-loan count.
  // Return one existing loan and resubmit the original title.
  await page.getByRole('link', { name: 'Mis préstamos' }).click();
  const existing = page.getByRole('listitem').filter({
    has: page.getByRole('link', { name: 'SQE borrow-limit-0', exact: true }),
  });
  const returning = page.waitForResponse(
    response => /\/api\/v1\/loans\/\d+\/return$/.test(response.url()) &&
      response.request().method() === 'POST',
  );
  await existing.getByRole('button', { name: 'Devolver' }).click();
  expect((await returning).status()).toBe(200);
  await expect(page.getByRole('status').filter({ hasText: /devuelto/ })).toBeVisible();

  await page.goto(target);
  const retried = responseFor(page, '/api/v1/loans');
  await borrow.click();
  const success = await retried;
  expect(success.status()).toBe(201);
  const created = await success.json();
  expect(created.book.id).toBe(fixture.book);
  expect(created.status).toBe('active');
  await expect(page.getByRole('status').filter({ hasText: 'Préstamo creado' })).toBeVisible();
  await saveCapture(page, info, 'borrow-after-correction');

  writeFileSync(resolve(destination, 'keyboard-observations.json'), JSON.stringify({
    test: info.title,
    focusOrder,
    submissionKey: 'Enter',
    loginStatus: 200,
    errorStatus: rejection.status(),
    errorDisplayed: activeLoanError,
    correction: 'Return one active loan and resubmit the original book.',
    correctedStatus: success.status(),
    createdLoanId: created.id,
  }, null, 2) + '\n');
});

test('U-B complete a return and verify the confirmation and saved status', async ({ page }, info) => {
  const fixture = fixtures['return-main'];
  await page.goto('/login');
  await credentials(page, fixture.email);
  await page.getByRole('link', { name: 'Mis préstamos' }).click();
  const loan = page.getByRole('listitem').filter({
    has: page.getByRole('link', { name: fixture.title, exact: true }),
  });
  await expect(loan).toBeVisible();
  const returning = responseFor(page, '/api/v1/loans/' + fixture.loan + '/return');
  await loan.getByRole('button', { name: 'Devolver' }).click();
  const response = await returning;
  expect(response.status()).toBe(200);
  expect((await response.json()).status).toBe('returned');
  await expect(page.getByRole('status').filter({ hasText: 'Préstamo #' + fixture.loan + ' devuelto.' })).toBeVisible();
  await saveCapture(page, info, 'return-confirmation');
  await page.reload();
  await expect(loan.getByText('Devuelto', { exact: true })).toBeVisible();
});
