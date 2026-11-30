# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: circulation.spec.cjs >> UC03-A1 · Guest signs in from book detail and resumes borrowing
- Location: tests/team/sultan/browser/circulation.spec.cjs:57:3

# Error details

```
Error: expect(page).toHaveURL(expected) failed

Expected pattern: /\/books\/2$/
Received string:  "http://127.0.0.1:15141/"
Timeout: 5000ms

Call log:
  - Expect "toHaveURL" with timeout 5000ms
    14 × locator resolved to <html lang="es">…</html>
       - unexpected value "http://127.0.0.1:15141/"

```

```yaml
- banner:
  - link "Biblioteca":
    - /url: /
    - img
    - text: Biblioteca
  - navigation:
    - link "Catálogo":
      - /url: /
    - link "Mis préstamos":
      - /url: /loans
    - link "Mis reservas":
      - /url: /reservations
    - link "Mi cuenta":
      - /url: /account
  - paragraph: SQE borrow-login
  - text: Socio
  - button "Salir"
- main:
  - heading "Catálogo" [level=1]
  - paragraph: Busca por título o ISBN y consulta la disponibilidad.
  - paragraph: 21 títulos
  - text: Buscar
  - textbox "Buscar":
    - /placeholder: Cien años de soledad, 9780307474728…
  - text: Disponibilidad
  - combobox "Disponibilidad":
    - option "Todos" [selected]
    - option "Con copias disponibles"
    - option "Sin copias disponibles"
  - button "Buscar"
  - link "s. f. 1 de 1 disponibles SQE borrow-limit Autor desconocido ISBN SQE-borrow-limit":
    - /url: /books/6
    - text: s. f. 1 de 1 disponibles
    - heading "SQE borrow-limit" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit
  - link "s. f. Sin copias disponibles SQE borrow-limit-0 Autor desconocido ISBN SQE-borrow-limit-0":
    - /url: /books/7
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-limit-0" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit-0
  - link "s. f. Sin copias disponibles SQE borrow-limit-1 Autor desconocido ISBN SQE-borrow-limit-1":
    - /url: /books/8
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-limit-1" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit-1
  - link "s. f. Sin copias disponibles SQE borrow-limit-2 Autor desconocido ISBN SQE-borrow-limit-2":
    - /url: /books/9
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-limit-2" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit-2
  - link "s. f. Sin copias disponibles SQE borrow-limit-3 Autor desconocido ISBN SQE-borrow-limit-3":
    - /url: /books/10
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-limit-3" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit-3
  - link "s. f. Sin copias disponibles SQE borrow-limit-4 Autor desconocido ISBN SQE-borrow-limit-4":
    - /url: /books/11
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-limit-4" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-limit-4
  - link "s. f. 1 de 1 disponibles SQE borrow-login Autor desconocido ISBN SQE-borrow-login":
    - /url: /books/2
    - text: s. f. 1 de 1 disponibles
    - heading "SQE borrow-login" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-login
  - link "s. f. Sin copias disponibles SQE borrow-main Autor desconocido ISBN SQE-borrow-main":
    - /url: /books/1
    - text: s. f. Sin copias disponibles
    - heading "SQE borrow-main" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-main
  - link "s. f. 2 de 2 disponibles SQE borrow-multi Autor desconocido ISBN SQE-borrow-multi":
    - /url: /books/3
    - text: s. f. 2 de 2 disponibles
    - heading "SQE borrow-multi" [level=3]
    - paragraph: Autor desconocido
    - text: ISBN SQE-borrow-multi
  - button "Anterior" [disabled]
  - text: Página 1 de 3
  - button "Siguiente"
- contentinfo:
  - text: Library Manager API · demo de portafolio
  - link "Código fuente":
    - /url: https://github.com/tmko33/library-manager
```

# Test source

```ts
  1   | const { expect, test } = require('playwright/test');
  2   | const fs = require('node:fs');
  3   | const path = require('node:path');
  4   | 
  5   | const evidence = path.resolve(process.env.SQE_BROWSER_EVIDENCE || 'docs/sultan/evidence/browser');
  6   | const fixture = JSON.parse(fs.readFileSync(process.env.SQE_FIXTURE || path.join(evidence, 'fixture.json')));
  7   | const password = 'test-circulation-123';
  8   | const api = '/api/v1';
  9   | const loanList = `${api}/loans`;
  10  | 
  11  | async function login(page, email) {
  12  |   await page.getByLabel('Correo electrónico').fill(email);
  13  |   await page.getByLabel('Contraseña').fill(password);
  14  |   const response = page.waitForResponse(r => r.url().endsWith('/auth/login') && r.status() === 200);
  15  |   await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  16  |   await response;
  17  |   await expect(page.getByRole('heading', { name: 'Ingresar', exact: true })).toHaveCount(0);
  18  | }
  19  | 
  20  | async function startSignedIn(page, email, targetPath) {
  21  |   await page.goto('/login');
  22  |   await login(page, email);
  23  |   await page.goto(targetPath);
  24  | }
  25  | 
  26  | async function json(page, url, options = {}) {
  27  |   const token = await page.evaluate(() => localStorage.getItem('library-manager.token'));
  28  |   const response = await page.request.fetch(url, {
  29  |     ...options, headers: token ? { Authorization: `Bearer ${token}` } : {},
  30  |   });
  31  |   expect(response.ok(), await response.text()).toBe(true);
  32  |   return response.json();
  33  | }
  34  | 
  35  | async function capture(page, testInfo, name) {
  36  |   const filename = path.join(evidence, `${name}.png`);
  37  |   await page.screenshot({ path: filename, fullPage: true });
  38  |   await testInfo.attach(name, { path: filename, contentType: 'image/png' });
  39  | }
  40  | 
  41  | async function matchingLoans(page, target) {
  42  |   const list = await json(page, `${loanList}?size=100`);
  43  |   return list.items.filter(loan => loan.book.id === target.book && loan.member_id === target.member);
  44  | }
  45  | 
  46  | async function assertCopyCount(page, target, expected) {
  47  |   expect((await json(page, `${api}/books/${target.book}`)).available_copies).toBe(expected);
  48  | }
  49  | 
  50  | for (const [key, label] of [
  51  |   ['borrow-main', 'UC03-M · Member borrows an available copy'],
  52  |   ['borrow-login', 'UC03-A1 · Guest signs in from book detail and resumes borrowing'],
  53  |   ['borrow-multi', 'UC03-A2 · Borrow one of two copies'],
  54  |   ['borrow-overdue', 'UC03-E1 · Existing overdue loan blocks borrowing'],
  55  |   ['borrow-limit', 'UC03-E2 · Five active loans block another borrow'],
  56  | ]) {
  57  |   test(label, async ({ page }, info) => {
  58  |     const data = fixture[key];
  59  |     const detail = `/books/${data.book}`;
  60  |     if (key === 'borrow-login') {
  61  |       await page.goto(detail);
  62  |       await page.getByRole('button', { name: 'Ingresar para pedir' }).click();
  63  |       await expect(page).toHaveURL(/\/login$/);
  64  |       await login(page, data.email);
  65  |       try {
> 66  |         await expect(page).toHaveURL(new RegExp(`/books/${data.book}$`));
      |                            ^ Error: expect(page).toHaveURL(expected) failed
  67  |       } catch (redirectError) {
  68  |         await capture(page, info, 'borrow-login-redirect');
  69  |         expect(await matchingLoans(page, data)).toEqual([]);
  70  |         await assertCopyCount(page, data, data.copies);
  71  |         throw redirectError;
  72  |       }
  73  |     } else {
  74  |       await startSignedIn(page, data.email, detail);
  75  |     }
  76  |     await expect(page.getByRole('heading', { name: data.title })).toBeVisible();
  77  |     await assertCopyCount(page, data, data.copies);
  78  |     await page.getByRole('button', { name: 'Pedir préstamo' }).click();
  79  |     if (['borrow-overdue', 'borrow-limit'].includes(key)) {
  80  |       const regex = key === 'borrow-overdue' ? /has overdue loans/ : /already has 5 active loans/;
  81  |       await expect(page.getByText(regex)).toBeVisible();
  82  |       await capture(page, info, key);
  83  |       await assertCopyCount(page, data, data.copies);
  84  |       expect(await matchingLoans(page, data)).toEqual([]);
  85  |       return;
  86  |     }
  87  |     await expect(page.getByText(/Préstamo creado/)).toBeVisible();
  88  |     await capture(page, info, key);
  89  |     const [loan, duplicate] = await matchingLoans(page, data);
  90  |     expect(duplicate).toBeUndefined();
  91  |     expect(loan).toMatchObject({ status: 'active', member_id: data.member, copy_id: data.copy });
  92  |     expect((await json(page, `${loanList}/${loan.id}`)).due_date).toBe(loan.due_date);
  93  |     await assertCopyCount(page, data, data.copies - 1);
  94  |     await page.goto('/loans');
  95  |     await expect(page.getByRole('link', { name: data.title })).toBeVisible();
  96  |   });
  97  | }
  98  | 
  99  | for (const [key, label] of [
  100 |   ['return-main', 'UC04-M · Owner returns their active loan'],
  101 |   ['return-late', 'UC04-A1 · Late return creates one fine'],
  102 |   ['return-staff', 'UC04-A2 · Librarian returns a member loan'],
  103 |   ['return-stale', 'UC04-E1 · Stale page sees already returned rejection'],
  104 |   ['return-missing', 'UC04-E2 · Network interruption during return leaves loan active'],
  105 | ]) {
  106 |   test(label, async ({ page }, info) => {
  107 |     const data = fixture[key];
  108 |     const staff = key === 'return-staff';
  109 |     const endpoint = `${loanList}/${data.loan}/return`;
  110 |     await startSignedIn(page, staff ? 'staff@sample.org' : data.email, staff ? '/staff/loans' : '/loans');
  111 |     const row = staff
  112 |       ? page.getByRole('row').filter({ hasText: data.title })
  113 |       : page.getByRole('listitem').filter({ has: page.getByRole('link', { name: data.title }) });
  114 |     const returnButton = row.getByRole('button', { name: 'Devolver' });
  115 |     await expect(returnButton).toBeVisible();
  116 |     await assertCopyCount(page, data, 0);
  117 | 
  118 |     if (key === 'return-stale') await json(page, endpoint, { method: 'POST' });
  119 |     if (key === 'return-missing') {
  120 |       await page.route(`**${endpoint}`, route => route.abort('failed'), { times: 1 });
  121 |     }
  122 |     await returnButton.click();
  123 |     if (key === 'return-stale') {
  124 |       await expect(page.getByText(/has already been returned/)).toBeVisible();
  125 |     } else if (key === 'return-missing') {
  126 |       await expect(page.getByText(/Failed to fetch/)).toBeVisible();
  127 |     } else {
  128 |       await expect(page.getByText(`Préstamo #${data.loan} devuelto.`)).toBeVisible();
  129 |       await expect(row.getByText('Devuelto', { exact: true })).toBeVisible();
  130 |     }
  131 |     await capture(page, info, key);
  132 |     const loan = await json(page, `${loanList}/${data.loan}`);
  133 |     const active = key === 'return-missing';
  134 |     expect(loan.status).toBe(active ? 'active' : 'returned');
  135 |     expect(Boolean(loan.returned_at)).toBe(!active);
  136 |     await assertCopyCount(page, data, active ? 0 : 1);
  137 |     expect(await matchingLoans(page, data)).toHaveLength(1);
  138 |     const fines = (await json(page, `${api}/fines?size=100`)).items.filter(f => f.loan_id === data.loan);
  139 |     expect(fines).toHaveLength(key === 'return-late' ? 1 : 0);
  140 |     if (key === 'return-late') expect(Number(fines[0].amount)).toBe(1);
  141 |   });
  142 | }
  143 | 
  144 | for (const actor of ['personal-member', 'personal-staff']) {
  145 |   for (const [slug, targetPath, name, record] of [
  146 |     ['loans', '/loans', 'Mis préstamos', fixture => fixture.title],
  147 |     ['reservations', '/reservations', 'Mis reservas', fixture => fixture.title],
  148 |     ['account', '/account', 'Mi cuenta', fixture => `Préstamo #${fixture.fineLoan} ·`],
  149 |   ]) {
  150 |     test(`FR13 · ${actor} sees only their own records on ${name}`, async ({ page }, info) => {
  151 |       const own = fixture[actor];
  152 |       const other = fixture[actor === 'personal-member' ? 'personal-staff' : 'personal-member'];
  153 |       await startSignedIn(page, own.email, targetPath);
  154 |       await expect(page.getByRole('heading', { name, level: 1 })).toBeVisible();
  155 |       const rows = page.getByRole('listitem');
  156 |       await expect(rows.filter({ hasText: record(own) })).toBeVisible();
  157 |       await capture(page, info, `fr13-${actor}-${slug}`);
  158 |       await expect(rows.filter({ hasText: record(other) })).toHaveCount(0, { timeout: 1500 });
  159 |     });
  160 |   }
  161 | }
  162 | 
```