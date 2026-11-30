const { expect, test } = require('playwright/test');
const fs = require('node:fs');
const path = require('node:path');

const evidence = path.resolve(process.env.SQE_BROWSER_EVIDENCE || 'docs/sultan/evidence/browser');
const fixture = JSON.parse(fs.readFileSync(process.env.SQE_FIXTURE || path.join(evidence, 'fixture.json')));
const password = 'test-circulation-123';
const api = '/api/v1';
const loanList = `${api}/loans`;

async function login(page, email) {
  await page.getByLabel('Correo electrónico').fill(email);
  await page.getByLabel('Contraseña').fill(password);
  const response = page.waitForResponse(r => r.url().endsWith('/auth/login') && r.status() === 200);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await response;
  await expect(page.getByRole('heading', { name: 'Ingresar', exact: true })).toHaveCount(0);
}

async function startSignedIn(page, email, targetPath) {
  await page.goto('/login');
  await login(page, email);
  await page.goto(targetPath);
}

async function json(page, url, options = {}) {
  const token = await page.evaluate(() => localStorage.getItem('library-manager.token'));
  const response = await page.request.fetch(url, {
    ...options, headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  expect(response.ok(), await response.text()).toBe(true);
  return response.json();
}

async function capture(page, testInfo, name) {
  const filename = path.join(evidence, `${name}.png`);
  await page.screenshot({ path: filename, fullPage: true });
  await testInfo.attach(name, { path: filename, contentType: 'image/png' });
}

async function matchingLoans(page, target) {
  const list = await json(page, `${loanList}?size=100`);
  return list.items.filter(loan => loan.book.id === target.book && loan.member_id === target.member);
}

async function assertCopyCount(page, target, expected) {
  expect((await json(page, `${api}/books/${target.book}`)).available_copies).toBe(expected);
}

for (const [key, label] of [
  ['borrow-main', 'UC03-M · Member borrows an available copy'],
  ['borrow-login', 'UC03-A1 · Guest signs in from book detail and resumes borrowing'],
  ['borrow-multi', 'UC03-A2 · Borrow one of two copies'],
  ['borrow-overdue', 'UC03-E1 · Existing overdue loan blocks borrowing'],
  ['borrow-limit', 'UC03-E2 · Five active loans block another borrow'],
]) {
  test(label, async ({ page }, info) => {
    const data = fixture[key];
    const detail = `/books/${data.book}`;
    if (key === 'borrow-login') {
      await page.goto(detail);
      await page.getByRole('button', { name: 'Ingresar para pedir' }).click();
      await expect(page).toHaveURL(/\/login$/);
      await login(page, data.email);
      try {
        await expect(page).toHaveURL(new RegExp(`/books/${data.book}$`));
      } catch (redirectError) {
        await capture(page, info, 'borrow-login-redirect');
        expect(await matchingLoans(page, data)).toEqual([]);
        await assertCopyCount(page, data, data.copies);
        throw redirectError;
      }
    } else {
      await startSignedIn(page, data.email, detail);
    }
    await expect(page.getByRole('heading', { name: data.title })).toBeVisible();
    await assertCopyCount(page, data, data.copies);
    await page.getByRole('button', { name: 'Pedir préstamo' }).click();
    if (['borrow-overdue', 'borrow-limit'].includes(key)) {
      const regex = key === 'borrow-overdue' ? /has overdue loans/ : /already has 5 active loans/;
      await expect(page.getByText(regex)).toBeVisible();
      await capture(page, info, key);
      await assertCopyCount(page, data, data.copies);
      expect(await matchingLoans(page, data)).toEqual([]);
      return;
    }
    await expect(page.getByText(/Préstamo creado/)).toBeVisible();
    await capture(page, info, key);
    const [loan, duplicate] = await matchingLoans(page, data);
    expect(duplicate).toBeUndefined();
    expect(loan).toMatchObject({ status: 'active', member_id: data.member, copy_id: data.copy });
    expect((await json(page, `${loanList}/${loan.id}`)).due_date).toBe(loan.due_date);
    await assertCopyCount(page, data, data.copies - 1);
    await page.goto('/loans');
    await expect(page.getByRole('link', { name: data.title })).toBeVisible();
  });
}

for (const [key, label] of [
  ['return-main', 'UC04-M · Owner returns their active loan'],
  ['return-late', 'UC04-A1 · Late return creates one fine'],
  ['return-staff', 'UC04-A2 · Librarian returns a member loan'],
  ['return-stale', 'UC04-E1 · Stale page sees already returned rejection'],
  ['return-missing', 'UC04-E2 · Network interruption during return leaves loan active'],
]) {
  test(label, async ({ page }, info) => {
    const data = fixture[key];
    const staff = key === 'return-staff';
    const endpoint = `${loanList}/${data.loan}/return`;
    await startSignedIn(page, staff ? 'staff@sample.org' : data.email, staff ? '/staff/loans' : '/loans');
    const row = staff
      ? page.getByRole('row').filter({ hasText: data.title })
      : page.getByRole('listitem').filter({ has: page.getByRole('link', { name: data.title }) });
    if (staff) {
      await expect(page.getByRole('table')).toBeVisible();
      const next = page.getByRole('button', { name: 'Siguiente' });
      for (let pageNumber = 2; pageNumber <= 10 && !(await row.count()); pageNumber++) {
        if (!(await next.isVisible()) || !(await next.isEnabled())) break;
        await next.click();
        await expect(page.getByText(new RegExp(`^Página ${pageNumber} de `))).toBeVisible();
      }
    }
    const returnButton = row.getByRole('button', { name: 'Devolver' });
    await expect(returnButton).toBeVisible();
    await assertCopyCount(page, data, 0);

    if (key === 'return-stale') await json(page, endpoint, { method: 'POST' });
    if (key === 'return-missing') {
      await page.route(`**${endpoint}`, route => route.abort('failed'), { times: 1 });
    }
    await returnButton.click();
    if (key === 'return-stale') {
      await expect(page.getByText(/has already been returned/)).toBeVisible();
    } else if (key === 'return-missing') {
      await expect(page.getByText(/Failed to fetch/)).toBeVisible();
    } else {
      await expect(page.getByText(`Préstamo #${data.loan} devuelto.`)).toBeVisible();
      await expect(row.getByText('Devuelto', { exact: true })).toBeVisible();
    }
    await capture(page, info, key);
    const loan = await json(page, `${loanList}/${data.loan}`);
    const active = key === 'return-missing';
    expect(loan.status).toBe(active ? 'active' : 'returned');
    expect(Boolean(loan.returned_at)).toBe(!active);
    await assertCopyCount(page, data, active ? 0 : 1);
    expect(await matchingLoans(page, data)).toHaveLength(1);
    const fines = (await json(page, `${api}/fines?size=100`)).items.filter(f => f.loan_id === data.loan);
    expect(fines).toHaveLength(key === 'return-late' ? 1 : 0);
    if (key === 'return-late') expect(Number(fines[0].amount)).toBe(1);
  });
}

for (const actor of ['personal-member', 'personal-staff']) {
  for (const [slug, targetPath, name, record] of [
    ['loans', '/loans', 'Mis préstamos', fixture => fixture.title],
    ['reservations', '/reservations', 'Mis reservas', fixture => fixture.title],
    ['account', '/account', 'Mi cuenta', fixture => `Préstamo #${fixture.fineLoan} ·`],
  ]) {
    test(`FR13 · ${actor} sees only their own records on ${name}`, async ({ page }, info) => {
      const own = fixture[actor];
      const other = fixture[actor === 'personal-member' ? 'personal-staff' : 'personal-member'];
      await startSignedIn(page, own.email, targetPath);
      await expect(page.getByRole('heading', { name, level: 1 })).toBeVisible();
      const rows = page.getByRole('listitem');
      await expect(rows.filter({ hasText: record(own) })).toBeVisible();
      await capture(page, info, `fr13-${actor}-${slug}`);
      await expect(rows.filter({ hasText: record(other) })).toHaveCount(0, { timeout: 1500 });
    });
  }
}
