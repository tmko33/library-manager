# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: circulation.spec.cjs >> FR13 · personal-staff sees only their own records on Mis préstamos
- Location: tests/team/sultan/browser/circulation.spec.cjs:150:5

# Error details

```
Error: expect(locator).toHaveCount(expected) failed

Locator:  getByRole('listitem').filter({ hasText: 'SQE personal-member' })
Expected: 0
Received: 1
Timeout:  1500ms

Call log:
  - Expect "toHaveCount" with timeout 1500ms
  - waiting for getByRole('listitem').filter({ hasText: 'SQE personal-member' })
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
        - heading "Mis préstamos" [level=1] [ref=f1e27]
        - paragraph [ref=f1e28]: Renueva o devuelve tus libros. Los préstamos vencidos generan multas.
      - list [ref=f1e29]:
        - listitem [ref=f1e30]:
          - generic [ref=f1e31]:
            - generic [ref=f1e32]:
              - generic [ref=f1e33]:
                - heading [level=2] [ref=f1e34]:
                  - link "SQE borrow-multi" [ref=f1e35] [cursor=pointer]:
                    - /url: /books/3
                - generic [ref=f1e36]: Activo
              - paragraph [ref=f1e37]: Prestado el 29 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e38]: "Renovaciones: 0"
            - generic [ref=f1e39]:
              - button "Renovar" [ref=f1e40]
              - button "Devolver" [ref=f1e41]
        - listitem [ref=f1e42]:
          - generic [ref=f1e43]:
            - generic [ref=f1e44]:
              - generic [ref=f1e45]:
                - heading [level=2] [ref=f1e46]:
                  - link "SQE borrow-main" [ref=f1e47] [cursor=pointer]:
                    - /url: /books/1
                - generic [ref=f1e48]: Activo
              - paragraph [ref=f1e49]: Prestado el 29 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e50]: "Renovaciones: 0"
            - generic [ref=f1e51]:
              - button "Renovar" [ref=f1e52]
              - button "Devolver" [ref=f1e53]
        - listitem [ref=f1e54]:
          - generic [ref=f1e56]:
            - generic [ref=f1e57]:
              - heading [level=2] [ref=f1e58]:
                - link "SQE fine-member" [ref=f1e59] [cursor=pointer]:
                  - /url: /books/21
              - generic [ref=f1e60]: Devuelto
            - paragraph [ref=f1e61]: Prestado el 14 nov 2026 · devolución 27 nov 2026 (venció hace 2 días)
            - paragraph [ref=f1e62]: "Renovaciones: 0 · devuelto el 29 nov 2026"
        - listitem [ref=f1e63]:
          - generic [ref=f1e64]:
            - generic [ref=f1e65]:
              - generic [ref=f1e66]:
                - heading [level=2] [ref=f1e67]:
                  - link "SQE personal-member" [ref=f1e68] [cursor=pointer]:
                    - /url: /books/20
                - generic [ref=f1e69]: Activo
              - paragraph [ref=f1e70]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e71]: "Renovaciones: 0"
            - generic [ref=f1e72]:
              - button "Renovar" [ref=f1e73]
              - button "Devolver" [ref=f1e74]
        - listitem [ref=f1e75]:
          - generic [ref=f1e77]:
            - generic [ref=f1e78]:
              - heading [level=2] [ref=f1e79]:
                - link "SQE fine-librarian" [ref=f1e80] [cursor=pointer]:
                  - /url: /books/19
              - generic [ref=f1e81]: Devuelto
            - paragraph [ref=f1e82]: Prestado el 14 nov 2026 · devolución 27 nov 2026 (venció hace 2 días)
            - paragraph [ref=f1e83]: "Renovaciones: 0 · devuelto el 29 nov 2026"
        - listitem [ref=f1e84]:
          - generic [ref=f1e85]:
            - generic [ref=f1e86]:
              - generic [ref=f1e87]:
                - heading [level=2] [ref=f1e88]:
                  - link "SQE personal-staff" [ref=f1e89] [cursor=pointer]:
                    - /url: /books/18
                - generic [ref=f1e90]: Activo
              - paragraph [ref=f1e91]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e92]: "Renovaciones: 0"
            - generic [ref=f1e93]:
              - button "Renovar" [ref=f1e94]
              - button "Devolver" [ref=f1e95]
        - listitem [ref=f1e96]:
          - generic [ref=f1e97]:
            - generic [ref=f1e98]:
              - generic [ref=f1e99]:
                - heading [level=2] [ref=f1e100]:
                  - link "SQE perf" [ref=f1e101] [cursor=pointer]:
                    - /url: /books/17
                - generic [ref=f1e102]: Activo
              - paragraph [ref=f1e103]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e104]: "Renovaciones: 0"
            - generic [ref=f1e105]:
              - button "Renovar" [ref=f1e106]
              - button "Devolver" [ref=f1e107]
        - listitem [ref=f1e108]:
          - generic [ref=f1e109]:
            - generic [ref=f1e110]:
              - generic [ref=f1e111]:
                - heading [level=2] [ref=f1e112]:
                  - link "SQE return-missing" [ref=f1e113] [cursor=pointer]:
                    - /url: /books/16
                - generic [ref=f1e114]: Activo
              - paragraph [ref=f1e115]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
              - paragraph [ref=f1e116]: "Renovaciones: 0"
            - generic [ref=f1e117]:
              - button "Renovar" [ref=f1e118]
              - button "Devolver" [ref=f1e119]
        - listitem [ref=f1e120]:
          - generic [ref=f1e122]:
            - generic [ref=f1e123]:
              - heading [level=2] [ref=f1e124]:
                - link "SQE return-stale" [ref=f1e125] [cursor=pointer]:
                  - /url: /books/15
              - generic [ref=f1e126]: Devuelto
            - paragraph [ref=f1e127]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
            - paragraph [ref=f1e128]: "Renovaciones: 0 · devuelto el 29 nov 2026"
        - listitem [ref=f1e129]:
          - generic [ref=f1e131]:
            - generic [ref=f1e132]:
              - heading [level=2] [ref=f1e133]:
                - link "SQE return-staff" [ref=f1e134] [cursor=pointer]:
                  - /url: /books/14
              - generic [ref=f1e135]: Devuelto
            - paragraph [ref=f1e136]: Prestado el 14 nov 2026 · devolución 13 dic 2026 (vence en 14 días)
            - paragraph [ref=f1e137]: "Renovaciones: 0 · devuelto el 29 nov 2026"
      - generic [ref=f1e138]:
        - button "Anterior" [disabled] [ref=f1e139]
        - generic [ref=f1e140]: Página 1 de 2
        - button "Siguiente" [ref=f1e141]
  - contentinfo [ref=f1e142]:
    - generic [ref=f1e143]:
      - generic [ref=f1e144]: Library Manager API · demo de portafolio
      - link "Código fuente" [ref=f1e145] [cursor=pointer]:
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