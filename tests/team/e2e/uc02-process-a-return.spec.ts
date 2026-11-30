// UC02: A librarian processes a return and verifies the fine.
// See UC02-process-a-return.md.
// The interface is in Spanish, so the expected texts are Spanish.
// Error details come from the API and are in English.
import { expect, test, type Page } from '@playwright/test'

import {
  ADMIN,
  dateFromToday,
  LIBRARIAN,
  LibraryApi,
  type Fine,
  type Loan,
  type TestBook,
  type TestMember,
} from './support/api'
import { makeOverdue } from './support/db'

// Documented business rules.
const FINE_PER_DAY = 0.5
const HOLD_DAYS = 3
const DAYS_LATE = 3
const EXPECTED_FINE = DAYS_LATE * FINE_PER_DAY

let api: LibraryApi

test.beforeEach(({ request }) => {
  api = new LibraryApi(request)
})

async function logIn(page: Page, account: { email: string; password: string }) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(account.email)
  await page.getByLabel('Contraseña').fill(account.password)
  await page.getByRole('button', { name: 'Entrar', exact: true }).click()
  await expect(page.getByRole('link', { name: 'Mis préstamos' })).toBeVisible()
}

/** Opens a tab of the staff panel the way a user does. */
async function openStaffTab(page: Page, tab: 'Préstamos' | 'Multas') {
  await page.getByRole('link', { name: 'Panel', exact: true }).click()
  await page.getByRole('link', { name: tab, exact: true }).click()
}

function loanRow(page: Page, book: TestBook) {
  return page.getByRole('row').filter({ hasText: book.title })
}

function fineRow(page: Page, loan: Loan) {
  return page
    .getByRole('row')
    .filter({ has: page.getByText(`Préstamo #${loan.id}`, { exact: true }) })
}

/** A member with one loan of a new book, optionally already overdue. */
async function prepareLoan(daysLate = 0) {
  const member = await api.createMember()
  const book = await api.createBookWithOneCopy()
  const loan = await api.borrow(member, book)
  if (daysLate > 0) makeOverdue(loan.id, daysLate)
  return { member, book, loan }
}

/** An overdue loan that has already been returned, leaving a pending fine. */
async function preparePendingFine() {
  const prepared = await prepareLoan(DAYS_LATE)
  await api.returnLoan(prepared.loan)
  const [fine] = await api.finesOf(prepared.member)
  return { ...prepared, fine }
}

/** The loan is saved as returned today and the copy is free again. */
async function expectSavedReturn(member: TestMember, book: TestBook) {
  const loans = await api.loansOf(member)
  expect(loans).toHaveLength(1)
  expect(loans[0].status).toBe('returned')
  expect(loans[0].returned_at).toBe(dateFromToday(0))
  expect(await api.availableCopies(book)).toBe(1)
}

/** Exactly one fine exists for the loan, with the expected amount and status. */
async function expectOneFine(member: TestMember, loan: Loan, status: Fine['status']) {
  const fines = await api.finesOf(member)
  expect(fines).toHaveLength(1)
  expect(fines[0].loan_id).toBe(loan.id)
  expect(Number(fines[0].amount)).toBe(EXPECTED_FINE)
  expect(fines[0].status).toBe(status)
  if (status === 'paid') expect(fines[0].paid_at).not.toBeNull()
  else expect(fines[0].paid_at).toBeNull()
}

test.describe('main flow', () => {
  test('UC02-M librarian returns an overdue loan, takes payment and sees it saved', async ({ page }) => {
    const { member, book, loan } = await prepareLoan(DAYS_LATE)
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Préstamos')

    await loanRow(page, book).getByRole('button', { name: 'Devolver' }).click()

    await expect(page.getByText(`Préstamo #${loan.id} devuelto.`)).toBeVisible()
    await expect(loanRow(page, book)).toContainText('Devuelto')
    await expectSavedReturn(member, book)
    await expectOneFine(member, loan, 'pending')

    await openStaffTab(page, 'Multas')
    const row = fineRow(page, loan)
    await expect(row).toContainText(`${EXPECTED_FINE.toFixed(2)} €`)
    await expect(row).toContainText(`${DAYS_LATE} day(s) overdue`)
    await expect(row).toContainText('Pendiente')
    // Waiving is reserved for administrators.
    await expect(row.getByRole('button', { name: 'Condonar' })).toHaveCount(0)
    const [fine] = await api.finesOf(member)
    await row.getByRole('button', { name: 'Pagar' }).click()

    await expect(page.getByText(`Multa #${fine.id} marcada como pagada.`)).toBeVisible()
    await page.reload()
    await expect(fineRow(page, loan)).toContainText('Pagada')
    await expect(fineRow(page, loan).getByRole('button')).toHaveCount(0)
    await expectOneFine(member, loan, 'paid')
  })
})

test.describe('alternative flows', () => {
  test('UC02-A1 a return on time creates no fine', async ({ page }) => {
    const { member, book, loan } = await prepareLoan()
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Préstamos')

    await loanRow(page, book).getByRole('button', { name: 'Devolver' }).click()

    await expect(page.getByText(`Préstamo #${loan.id} devuelto.`)).toBeVisible()
    await expectSavedReturn(member, book)
    expect(await api.finesOf(member)).toHaveLength(0)
  })

  test('UC02-A2 the returned copy is held for the member waiting for it', async ({ page }) => {
    const { member, book, loan } = await prepareLoan()
    const waiting = await api.createMember()
    await api.reserve(waiting, book)
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Préstamos')

    await loanRow(page, book).getByRole('button', { name: 'Devolver' }).click()

    await expect(page.getByText(`Préstamo #${loan.id} devuelto.`)).toBeVisible()
    await expectSavedReturn(member, book)
    const reservations = await api.reservationsOf(waiting)
    expect(reservations).toHaveLength(1)
    expect(reservations[0].status).toBe('pending')
    expect(reservations[0].expires_at).toBe(dateFromToday(HOLD_DAYS))
  })

  test('UC02-A3 an administrator waives the fine', async ({ page }) => {
    const { member, loan, fine } = await preparePendingFine()
    await logIn(page, ADMIN)
    await openStaffTab(page, 'Multas')

    await fineRow(page, loan).getByRole('button', { name: 'Condonar' }).click()

    await expect(page.getByText(`Multa #${fine.id} condonada.`)).toBeVisible()
    await page.reload()
    await expect(fineRow(page, loan)).toContainText('Condonada')
    await expect(fineRow(page, loan).getByRole('button')).toHaveCount(0)
    await expectOneFine(member, loan, 'waived')
  })
})

test.describe('exception flows', () => {
  test('UC02-E1 a loan already returned elsewhere is not returned or fined twice', async ({ page }) => {
    const { member, book, loan } = await prepareLoan(DAYS_LATE)
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Préstamos')
    const returnButton = loanRow(page, book).getByRole('button', { name: 'Devolver' })
    await expect(returnButton).toBeVisible()
    // Another staff member records the return while this list is still open.
    await api.returnLoan(loan)

    await returnButton.click()

    await expect(page.getByText(`Loan ${loan.id} has already been returned.`)).toBeVisible()
    await expectSavedReturn(member, book)
    await expectOneFine(member, loan, 'pending')
  })

  test('UC02-E2 a fine already paid elsewhere cannot be paid again', async ({ page }) => {
    const { member, loan, fine } = await preparePendingFine()
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Multas')
    const payButton = fineRow(page, loan).getByRole('button', { name: 'Pagar' })
    await expect(payButton).toBeVisible()
    // Another staff member takes the payment while this list is still open.
    const paid = await api.payFine(fine)

    await payButton.click()

    await expect(page.getByText('Only pending fines can be paid.')).toBeVisible()
    await expectOneFine(member, loan, 'paid')
    expect((await api.finesOf(member))[0].paid_at).toBe(paid.paid_at)
  })

  test('UC02-E3 a member cannot open the staff panel or settle the fine', async ({ page }) => {
    const { member, loan, fine } = await preparePendingFine()
    await logIn(page, member)
    await expect(page.getByRole('link', { name: 'Panel', exact: true })).toHaveCount(0)

    await page.goto('/staff/fines')

    await expect(page).toHaveURL('/')
    await expect(page.getByRole('heading', { name: 'Panel de staff' })).toHaveCount(0)
    expect(await api.payFineStatusAs(member, fine)).toBe(403)
    await expectOneFine(member, loan, 'pending')
  })

  test('UC02-E4 a librarian cannot waive the fine, even with a direct request', async ({ page }) => {
    const { member, loan, fine } = await preparePendingFine()
    await logIn(page, LIBRARIAN)
    await openStaffTab(page, 'Multas')
    const row = fineRow(page, loan)
    await expect(row).toContainText('Pendiente')
    await expect(row.getByRole('button', { name: 'Condonar' })).toHaveCount(0)

    // Hiding the button is not enough: the API itself must refuse.
    expect(await api.waiveFineStatusAsLibrarian(fine)).toBe(403)

    await page.reload()
    await expect(row).toContainText('Pendiente')
    await expectOneFine(member, loan, 'pending')
  })
})
