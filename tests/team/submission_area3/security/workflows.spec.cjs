const { execFileSync } = require('node:child_process');
const { randomUUID } = require('node:crypto');
const { test, expect } = require('playwright/test');

const staff = { email: 'librarian@library.dev', password: 'library12345' };
const password = 'area3-local-synthetic-1';
const auth = token => ({ Authorization: `Bearer ${token}` });

async function api(request, method, path, { token, data, form, status = 200 } = {}) {
  const response = await request.fetch(`/api/v1${path}`, {
    method, data, form, headers: token ? auth(token) : {},
  });
  expect(response.status(), `${method} ${path}`).toBe(status);
  return response.json();
}

const get = (request, path, token) => api(request, 'GET', path, { token });
const post = (request, path, token, data, status = 200) =>
  api(request, 'POST', path, { token, data, status });

async function token(request, account) {
  return (await api(request, 'POST', '/auth/login', {
    form: { username: account.email, password: account.password },
  })).access_token;
}

async function login(page, account) {
  if (page.url() !== 'about:blank') {
    await page.evaluate(() => localStorage.removeItem('library-manager.token'));
  }
  await page.goto('/login');
  await page.getByLabel('Correo electrónico').fill(account.email);
  await page.getByLabel('Contraseña').fill(account.password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page).not.toHaveURL(/login$/);
}

async function setup(request, names = ['borrower', 'first', 'second']) {
  const suffix = randomUUID().replaceAll('-', '').slice(0, 12);
  const staffToken = await token(request, staff);
  const accounts = {};
  for (const name of names) {
    const email = `area3-${name}-${suffix}@library.dev`;
    const account = await post(request, '/members', staffToken, {
      email, full_name: `Synthetic Area 3 ${name} ${suffix}`, password,
    }, 201);
    accounts[name] = { id: account.id, email, password, token: await token(request, { email, password }) };
  }
  const branch = (await get(request, '/branches?size=1', staffToken)).items[0];
  const title = `Area 3 title ${suffix}`;
  const book = await post(request, '/books', staffToken, { title, isbn: `S${suffix}` }, 201);
  await post(request, `/books/${book.id}/copies`, staffToken, {
    book_id: book.id, branch_id: branch.id, inventory_code: `area3-${suffix}`,
  }, 201);
  return { accounts, staffToken, book, title };
}

async function queue(request) {
  const f = await setup(request, ['borrower', 'first', 'second', 'outsider']);
  const { accounts, book } = f;
  const loan = await post(request, '/loans', accounts.borrower.token, { book_id: book.id }, 201);
  const first = await post(request, '/reservations', accounts.first.token, { book_id: book.id }, 201);
  const second = await post(request, '/reservations', accounts.second.token, { book_id: book.id }, 201);
  return { ...f, loan, first, second };
}

async function returnLoan(request, f) {
  const returned = await post(request, `/loans/${f.loan.id}/return`, f.staffToken);
  expect(returned.status).toBe('returned');
  const hold = await reservation(request, f, f.first);
  expect(hold.expires_at).toBeTruthy();
  return hold;
}

const reservation = (request, f, item) =>
  get(request, `/reservations/${item.id}`, f.staffToken);

async function borrowUI(page, f, account, result = /Préstamo creado/, status = 201) {
  await login(page, account);
  await page.goto(`/books/${f.book.id}`);
  const exchange = page.waitForResponse(response =>
    response.url().endsWith('/api/v1/loans') && response.request().method() === 'POST',
  );
  await page.getByRole('button', { name: /Pedir préstamo/ }).click();
  expect((await exchange).status()).toBe(status);
  await expect(page.getByText(result)).toBeVisible();
}

async function loansForBook(request, f, account) {
  const { items } = await get(request, `/loans?size=100&member_id=${account.id}`, f.staffToken);
  return items.filter(item => item.book.id === f.book.id);
}

async function cancelUI(page, f, account, id) {
  await login(page, account);
  await page.goto('/reservations');
  const row = page.getByRole('listitem').filter({ hasText: f.title });
  const exchange = page.waitForResponse(response =>
    response.url().endsWith(`/api/v1/reservations/${id}`) && response.request().method() === 'DELETE',
  );
  await row.getByRole('button', { name: 'Cancelar' }).click();
  expect((await exchange).status()).toBe(200);
  await expect(page.getByText(`Reserva #${id} cancelada.`)).toBeVisible();
  await expect(row.getByText('Cancelada', { exact: true })).toBeVisible();
  await page.reload();
  await expect(row.getByText('Cancelada', { exact: true })).toBeVisible();
}

async function capture(page, info, label) {
  const file = info.outputPath(`${label}.png`);
  await page.screenshot({ path: file, fullPage: true });
  await info.attach(label, { path: file, contentType: 'image/png' });
}

async function browserAction(page, method, path) {
  // Use the signed-in browser’s own session to send an ordinary API request.
  return page.evaluate(async ({ method, path }) => {
    const token = localStorage.getItem('library-manager.token');
    const response = await fetch(`/api/v1${path}`, {
      method, headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    return { status: response.status, body: await response.json() };
  }, { method, path });
}

function setHoldDate(id, days) {
  const db = process.env.AREA3_DB_CONTAINER || 'sqe-area3-db';
  if (!/^sqe-area3-[a-z0-9-]+$/.test(db) || !Number.isSafeInteger(id) || ![-1, 0].includes(days)) {
    throw new Error('Refuse to alter anything except the isolated Area 3 fixture.');
  }
  const sql = `UPDATE reservations SET expires_at = CURRENT_DATE + (${days}) WHERE id = ${id} AND status = 'pending'`;
  const output = execFileSync('docker', [
    'exec', db, 'psql', '-U', 'postgres', '-d', 'team_area3', '-v', 'ON_ERROR_STOP=1', '-c', sql,
  ], { encoding: 'utf8' });
  expect(output).toContain('UPDATE 1');
}

test('[UC05 main / SEC-04] member cancels their pending reservation from My reservations',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await cancelUI(page, f, f.accounts.first, f.first.id);
    expect((await reservation(request, f, f.first)).status).toBe('cancelled');
    expect((await reservation(request, f, f.second)).status).toBe('pending');
    await capture(page, info, 'UC05-main-cancelled');
  });

test('[UC05 A1] cancelling the head allows the next member to collect after return',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await cancelUI(page, f, f.accounts.first, f.first.id);
    await post(request, `/loans/${f.loan.id}/return`, f.staffToken);
    const second = await reservation(request, f, f.second);
    expect(second.expires_at).toBeTruthy();
    expect(second.status).toBe('pending');
    await borrowUI(page, f, f.accounts.second);
    expect((await reservation(request, f, f.second)).status).toBe('fulfilled');
    expect(await loansForBook(request, f, f.accounts.second)).toHaveLength(1);
    await capture(page, info, 'UC05-A1-next-member-collected');
  });

test('[UC05 A2] cancelling the second entry preserves the first member’s priority',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await cancelUI(page, f, f.accounts.second, f.second.id);
    await returnLoan(request, f);
    expect((await reservation(request, f, f.first)).status).toBe('pending');
    expect((await reservation(request, f, f.second)).status).toBe('cancelled');
    await capture(page, info, 'UC05-A2-second-entry-cancelled');
  });

test('[UC05 E1 / SEC-05] cancelling another member’s pending reservation is denied',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await login(page, f.accounts.first);
    await page.goto('/reservations');
    await expect(page.getByText(f.title)).toBeVisible();
    const before = await reservation(request, f, f.second);
    const denied = await browserAction(page, 'DELETE', `/reservations/${f.second.id}`);
    expect(denied.status).toBe(403);
    expect(denied.body.code).toBe('forbidden');
    expect(await reservation(request, f, f.second)).toEqual(before);
    await capture(page, info, 'UC05-E1-own-queue-visible');
  });

test('[UC05 E2] repeated cancellation preserves the cancelled record',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await cancelUI(page, f, f.accounts.first, f.first.id);
    const before = await reservation(request, f, f.first);
    const result = await browserAction(page, 'DELETE', `/reservations/${f.first.id}`);
    expect(result.status).toBe(409);
    expect(result.body.code).toBe('reservation_not_pending');
    expect(await reservation(request, f, f.first)).toEqual(before);
    await capture(page, info, 'UC05-E2-no-second-cancel');
  });

test('[UC06 main] first member collects a title before the hold expires',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await returnLoan(request, f);
    await borrowUI(page, f, f.accounts.first);
    expect((await reservation(request, f, f.first)).status).toBe('fulfilled');
    expect((await reservation(request, f, f.second)).status).toBe('pending');
    expect(await loansForBook(request, f, f.accounts.first)).toHaveLength(1);
    expect((await get(request, `/books/${f.book.id}`)).available_copies).toBe(0);
    await capture(page, info, 'UC06-main-head-collects');
  });

test('[UC06 A1 / SEC-06] librarian expires yesterday’s hold, then next member collects',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await returnLoan(request, f);
    setHoldDate(f.first.id, -1);
    await login(page, staff);
    const expiry = await browserAction(page, 'POST', '/reservations/expire');
    expect(expiry.status).toBe(200);
    expect(expiry.body.expired).toBeGreaterThanOrEqual(1);
    expect((await reservation(request, f, f.first)).status).toBe('expired');
    await page.context().clearCookies();
    await page.evaluate(() => localStorage.clear());
    await borrowUI(page, f, f.accounts.second);
    expect((await reservation(request, f, f.second)).status).toBe('fulfilled');
    expect(await loansForBook(request, f, f.accounts.second)).toHaveLength(1);
    await capture(page, info, 'UC06-A1-expiry-and-next-member');
  });

test('[UC06 A2] a hold expiring today still belongs to the first member',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await returnLoan(request, f);
    setHoldDate(f.first.id, 0);
    await post(request, '/reservations/expire', f.staffToken);
    expect((await reservation(request, f, f.first)).status).toBe('pending');
    await borrowUI(page, f, f.accounts.first);
    expect((await reservation(request, f, f.first)).status).toBe('fulfilled');
    expect((await reservation(request, f, f.second)).status).toBe('pending');
    await capture(page, info, 'UC06-A2-hold-still-valid-today');
  });

test('[UC06 E1] a non-queued member cannot collect a title on hold',
  async ({ page, request }, info) => {
    const f = await queue(request);
    const hold = await returnLoan(request, f);
    await borrowUI(page, f, f.accounts.outsider, /reserved for another member/, 409);
    expect(await reservation(request, f, f.first)).toEqual(hold);
    expect(await loansForBook(request, f, f.accounts.outsider)).toHaveLength(0);
    expect((await get(request, `/books/${f.book.id}`)).available_copies).toBe(1);
    await capture(page, info, 'UC06-E1-held-title-refusal');
  });

test('[UC06 E2 / SEC-07] a member cannot run staff hold expiry',
  async ({ page, request }, info) => {
    const f = await queue(request);
    await returnLoan(request, f);
    setHoldDate(f.first.id, -1);
    const before = await reservation(request, f, f.first);
    await login(page, f.accounts.first);
    await page.goto('/reservations');
    await expect(page.getByRole('heading', { name: 'Mis reservas' })).toBeVisible();
    const expiry = await browserAction(page, 'POST', '/reservations/expire');
    expect(expiry.status).toBe(403);
    expect(await reservation(request, f, f.first)).toEqual(before);
    await capture(page, info, 'UC06-E2-member-cannot-expire');
  });

test('[SEC-01] member borrows an available title for self through the browser',
  async ({ page, request }, info) => {
    const f = await setup(request, ['borrower']);
    await borrowUI(page, f, f.accounts.borrower);
    const rows = await loansForBook(request, f, f.accounts.borrower);
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({ status: 'active', member_id: f.accounts.borrower.id });
    await capture(page, info, 'SEC-01-own-borrow-allowed');
  });

test('[SEC-02] member cannot borrow a title for another member',
  async ({ page, request }) => {
    const f = await setup(request, ['borrower', 'outsider']);
    await login(page, f.accounts.borrower);
    const before = await get(request, `/books/${f.book.id}`);
    const denied = await page.evaluate(async ({ book, receiver }) => {
      const token = localStorage.getItem('library-manager.token');
      const response = await fetch('/api/v1/loans', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id: book, member_id: receiver }),
      });
      return { status: response.status, body: await response.json() };
    }, { book: f.book.id, receiver: f.accounts.outsider.id });
    expect(denied.status).toBe(403);
    expect(denied.body.code).toBe('forbidden');
    expect((await get(request, `/books/${f.book.id}`)).available_copies).toBe(before.available_copies);
    expect(await loansForBook(request, f, f.accounts.outsider)).toHaveLength(0);
  });

test('[SEC-03] unrelated member is denied return; librarian can return the same loan',
  async ({ page, request }) => {
    const f = await queue(request);
    const path = `/loans/${f.loan.id}`;
    const before = await get(request, path, f.staffToken);
    await login(page, f.accounts.outsider);
    const denied = await browserAction(page, 'POST', `${path}/return`);
    expect(denied.status).toBe(403);
    expect(await get(request, path, f.staffToken)).toEqual(before);
    await page.evaluate(() => localStorage.clear());
    await login(page, staff);
    const allowed = await browserAction(page, 'POST', `${path}/return`);
    expect(allowed.status).toBe(200);
    expect((await get(request, path, f.staffToken)).status).toBe('returned');
    expect((await get(request, `/books/${f.book.id}`)).available_copies).toBe(1);
  });
