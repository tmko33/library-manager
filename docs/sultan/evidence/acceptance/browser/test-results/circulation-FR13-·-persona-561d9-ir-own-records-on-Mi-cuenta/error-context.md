# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: circulation.spec.cjs >> FR13 · personal-staff sees only their own records on Mi cuenta
- Location: tests/team/sultan/browser/circulation.spec.cjs:150:5

# Error details

```
Error: expect(locator).toHaveCount(expected) failed

Locator:  getByRole('listitem').filter({ hasText: 'Préstamo #16 ·' })
Expected: 0
Received: 1
Timeout:  1500ms

Call log:
  - Expect "toHaveCount" with timeout 1500ms
  - waiting for getByRole('listitem').filter({ hasText: 'Préstamo #16 ·' })
    16 × locator resolved to 1 element
       - unexpected value "1"

```

# Page snapshot

```yaml
- generic [ref=f1e3]:
  - banner [ref=f1e4]:
    - generic [ref=f1e5]:
      - link "Biblioteca" [ref=f1e6] [cursor=pointer]:
        - /url: /
      - navigation [ref=f1e12]:
        - link "Catálogo" [ref=f1e13] [cursor=pointer]:
          - /url: /
        - link "Mis préstamos" [ref=f1e14] [cursor=pointer]:
          - /url: /loans
        - link "Mis reservas" [ref=f1e15] [cursor=pointer]:
          - /url: /reservations
        - link "Mi cuenta" [ref=f1e16] [cursor=pointer]:
          - /url: /account
        - link "Panel" [ref=f1e17] [cursor=pointer]:
          - /url: /staff
      - generic [ref=f1e18]:
        - generic [ref=f1e19]:
          - paragraph [ref=f1e20]: SQE personal-staff
          - generic [ref=f1e21]: Bibliotecario
        - button "Salir" [ref=f1e23]
  - main [ref=f1e24]:
    - generic [ref=f1e25]:
      - generic [ref=f1e26]:
        - heading "Mi cuenta" [level=1] [ref=f1e27]
        - paragraph [ref=f1e28]: Datos del socio y estado de multas.
      - generic [ref=f1e29]:
        - generic [ref=f1e30]:
          - generic [ref=f1e31]:
            - heading "SQE personal-staff" [level=2] [ref=f1e32]
            - paragraph [ref=f1e33]: personal-staff@sample.org
          - generic [ref=f1e34]: Bibliotecario
        - generic [ref=f1e35]:
          - generic [ref=f1e36]:
            - term [ref=f1e37]: Teléfono
            - definition [ref=f1e38]: —
          - generic [ref=f1e39]:
            - term [ref=f1e40]: Dirección
            - definition [ref=f1e41]: —
          - generic [ref=f1e42]:
            - term [ref=f1e43]: Miembro desde
            - definition [ref=f1e44]: 29 nov 2026
          - generic [ref=f1e45]:
            - term [ref=f1e46]: Membresía hasta
            - definition [ref=f1e47]: Sin límite
      - generic [ref=f1e48]:
        - generic [ref=f1e49]:
          - heading "Multas" [level=2] [ref=f1e50]
          - paragraph [ref=f1e51]:
            - text: "Pendiente:"
            - generic [ref=f1e52]: 3.00 €
        - list [ref=f1e53]:
          - listitem [ref=f1e54]:
            - generic [ref=f1e55]:
              - paragraph [ref=f1e56]: 1.00 € · 2 day(s) overdue
              - paragraph [ref=f1e57]: "Préstamo #8 · 29 nov 2026"
            - generic [ref=f1e58]: Pendiente
          - listitem [ref=f1e59]:
            - generic [ref=f1e60]:
              - paragraph [ref=f1e61]: 1.00 € · Synthetic late return
              - paragraph [ref=f1e62]: "Préstamo #16 · 29 nov 2026"
            - generic [ref=f1e63]: Pendiente
          - listitem [ref=f1e64]:
            - generic [ref=f1e65]:
              - paragraph [ref=f1e66]: 1.00 € · Synthetic late return
              - paragraph [ref=f1e67]: "Préstamo #14 · 29 nov 2026"
            - generic [ref=f1e68]: Pendiente
  - contentinfo [ref=f1e69]:
    - generic [ref=f1e70]:
      - generic [ref=f1e71]: Library Manager API · demo de portafolio
      - link "Código fuente" [ref=f1e72] [cursor=pointer]:
        - /url: https://github.com/tmko33/library-manager
```

# Test source

```ts
  58  |     const data = fixture[key];
  59  |     const detail = `/books/${data.book}`;
  60  |     if (key === 'borrow-login') {
  61  |       await page.goto(detail);
  62  |       await page.getByRole('button', { name: 'Ingresar para pedir' }).click();
  63  |       await expect(page).toHaveURL(/\/login$/);
  64  |       await login(page, data.email);
  65  |       try {
  66  |         await expect(page).toHaveURL(new RegExp(`/books/${data.book}$`));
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
> 158 |       await expect(rows.filter({ hasText: record(other) })).toHaveCount(0, { timeout: 1500 });
      |                                                             ^ Error: expect(locator).toHaveCount(expected) failed
  159 |     });
  160 |   }
  161 | }
  162 | 
```