// UC01: A member borrows a book. See UC01-borrow-a-book.md.
// The interface is in Spanish, so the expected texts are Spanish.
// Error details come from the API and are in English.
import { expect, test, type Page } from '@playwright/test'

import { dateFromToday, LibraryApi, type TestBook, type TestMember } from './support/api'

// Documented business rules.
const LOAN_PERIOD_DAYS = 14
const MAX_ACTIVE_LOANS = 5

const BORROWED = 'Préstamo creado. Revisa la fecha de devolución en "Mis préstamos".'

let api: LibraryApi

test.beforeEach(({ request }) => {
  api = new LibraryApi(request)
})

/** Fills in the login form that is on the screen. */
async function submitLogin(page: Page, member: TestMember) {
  await page.getByLabel('Correo electrónico').fill(member.email)
  await page.getByLabel('Contraseña').fill(member.password)
  await page.getByRole('button', { name: 'Entrar', exact: true }).click()
}

async function logIn(page: Page, member: TestMember) {
  await page.goto('/login')
  await submitLogin(page, member)
  // The member's own menu appears once the session has started.
  await expect(page.getByRole('link', { name: 'Mis préstamos' })).toBeVisible()
}

function rowFor(page: Page, book: TestBook) {
  return page.getByRole('listitem').filter({ hasText: book.title })
}

/** Postcondition of every successful borrow: the loan is saved and shown after a reload. */
async function expectSavedLoan(page: Page, member: TestMember, book: TestBook) {
  const loans = await api.loansOf(member)
  expect(loans).toHaveLength(1)
  const loan = loans[0]
  expect(loan.book.id).toBe(book.id)
  expect(loan.status).toBe('active')
  expect(loan.returned_at).toBeNull()
  expect(loan.renewals).toBe(0)
  const days = (Date.parse(loan.due_date) - Date.parse(loan.loan_date)) / 86_400_000
  expect(days).toBe(LOAN_PERIOD_DAYS)
  expect(await api.availableCopies(book)).toBe(0)

  await page.getByRole('link', { name: 'Mis préstamos' }).click()
  await expect(rowFor(page, book)).toContainText('Activo')
  await page.reload()
  const dueDate = await page.evaluate(
    (iso) => new Intl.DateTimeFormat('es', { dateStyle: 'medium' }).format(new Date(`${iso}T00:00:00`)),
    loan.due_date,
  )
  await expect(rowFor(page, book)).toContainText('Activo')
  await expect(rowFor(page, book)).toContainText(`devolución ${dueDate}`)
}

/** Postcondition of every refused borrow: nothing was saved. */
async function expectNoNewLoan(member: TestMember, book: TestBook, loansBefore: number) {
  const loans = await api.loansOf(member)
  expect(loans).toHaveLength(loansBefore)
  expect(loans.filter((loan) => loan.book.id === book.id)).toHaveLength(0)
  expect(await api.availableCopies(book)).toBe(1)
}

test.describe('main flow', () => {
  test('UC01-M member finds a book, borrows it and still sees it after reloading', async ({ page }) => {
    const member = await api.createMember()
    const book = await api.createBookWithOneCopy()
    await logIn(page, member)

    await page.getByRole('textbox', { name: 'Buscar' }).fill(book.title)
    await page.getByRole('button', { name: 'Buscar' }).click()
    await page.getByRole('link', { name: book.title }).click()
    await expect(page.getByText('1 de 1 disponibles')).toBeVisible()

    await page.getByRole('button', { name: 'Pedir préstamo' }).click()

    await expect(page.getByText(BORROWED)).toBeVisible()
    await expect(page.getByText('Sin copias disponibles')).toBeVisible()
    await expectSavedLoan(page, member, book)
  })
})

test.describe('alternative flows', () => {
  test('UC01-A1 visitor logs in from the book page and returns to it to borrow', async ({ page }) => {
    const member = await api.createMember()
    const book = await api.createBookWithOneCopy()
    await page.goto(`/books/${book.id}`)

    await page.getByRole('button', { name: 'Ingresar para pedir' }).click()
    await submitLogin(page, member)

    await expect(page).toHaveURL(`/books/${book.id}`)
    await page.getByRole('button', { name: 'Pedir préstamo' }).click()
    await expect(page.getByText(BORROWED)).toBeVisible()
    await expectSavedLoan(page, member, book)
  })

  test('UC01-A2 with no copy available the member reserves the title instead', async ({ page }) => {
    const member = await api.createMember()
    const holder = await api.createMember()
    const book = await api.createBookWithOneCopy()
    await api.borrow(holder, book)
    await logIn(page, member)
    await page.goto(`/books/${book.id}`)

    await expect(page.getByRole('button', { name: 'Pedir préstamo' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Reservar' }).click()

    await expect(page.getByText('Reserva creada. Entrarás en la cola de espera del título.')).toBeVisible()
    const reservations = await api.reservationsOf(member)
    expect(reservations).toHaveLength(1)
    expect(reservations[0].book.id).toBe(book.id)
    expect(reservations[0].status).toBe('pending')
    expect(await api.loansOf(member)).toHaveLength(0)

    await page.getByRole('link', { name: 'Mis reservas' }).click()
    await page.reload()
    await expect(rowFor(page, book)).toContainText('Pendiente')
  })

  test('UC01-A3 first member in the queue borrows the returned copy', async ({ page }) => {
    const member = await api.createMember()
    const holder = await api.createMember()
    const book = await api.createBookWithOneCopy()
    const holderLoan = await api.borrow(holder, book)
    await api.reserve(member, book)
    await api.returnLoan(holderLoan)
    await logIn(page, member)
    await page.goto(`/books/${book.id}`)

    await page.getByRole('button', { name: 'Pedir préstamo' }).click()

    await expect(page.getByText(BORROWED)).toBeVisible()
    const reservations = await api.reservationsOf(member)
    expect(reservations.map((reservation) => reservation.status)).toEqual(['fulfilled'])
    await expectSavedLoan(page, member, book)
    await page.getByRole('link', { name: 'Mis reservas' }).click()
    await expect(rowFor(page, book)).toContainText('Cumplida')
  })
})

test.describe('exception flows', () => {
  test(`UC01-E1 a member with ${MAX_ACTIVE_LOANS} active loans is refused another`, async ({ page }) => {
    const member = await api.createMember()
    for (let i = 0; i < MAX_ACTIVE_LOANS; i += 1) {
      await api.borrow(member, await api.createBookWithOneCopy())
    }
    const book = await api.createBookWithOneCopy()
    await logIn(page, member)
    await page.goto(`/books/${book.id}`)

    await page.getByRole('button', { name: 'Pedir préstamo' }).click()

    await expect(page.getByText(`The member already has ${MAX_ACTIVE_LOANS} active loans.`)).toBeVisible()
    await expectNoNewLoan(member, book, MAX_ACTIVE_LOANS)
  })

  test('UC01-E2 a copy held for another member in the queue is refused', async ({ page }) => {
    const member = await api.createMember()
    const holder = await api.createMember()
    const waiting = await api.createMember()
    const book = await api.createBookWithOneCopy()
    const holderLoan = await api.borrow(holder, book)
    await api.reserve(waiting, book)
    await api.returnLoan(holderLoan)
    await logIn(page, member)
    await page.goto(`/books/${book.id}`)

    await page.getByRole('button', { name: 'Pedir préstamo' }).click()

    await expect(
      page.getByText('This title is reserved for another member in the waiting queue.'),
    ).toBeVisible()
    await expectNoNewLoan(member, book, 0)
    expect((await api.reservationsOf(waiting)).map((r) => r.status)).toEqual(['pending'])
  })

  test('UC01-E3 a member whose membership has expired is refused', async ({ page }) => {
    const member = await api.createMember({ membershipExpiresAt: dateFromToday(-2) })
    const book = await api.createBookWithOneCopy()
    await logIn(page, member)
    await page.goto(`/books/${book.id}`)

    await page.getByRole('button', { name: 'Pedir préstamo' }).click()

    await expect(page.getByText('This membership has expired.')).toBeVisible()
    await expectNoNewLoan(member, book, 0)
  })
})
