// Talks to the API to prepare each test's data and to check what was saved.
// Every test creates its own members and books, so tests do not depend on each
// other and can be run again without resetting the database.
import { expect, type APIRequestContext, type APIResponse } from '@playwright/test'

const API = process.env.API_URL ?? 'http://localhost:8000'

// Published demo accounts from app/demo_data.py (local test data only).
export const LIBRARIAN = { email: 'librarian@library.dev', password: 'library12345' }
export const ADMIN = { email: 'admin@library.dev', password: LIBRARIAN.password }
// Password given to the members that the tests create.
const TEST_PASSWORD = 'uc-test-member-1'

export interface TestMember {
  id: number
  email: string
  password: string
  token: string
}

export interface TestBook {
  id: number
  title: string
}

export interface Loan {
  id: number
  member_id: number
  book: { id: number; title: string }
  loan_date: string
  due_date: string
  returned_at: string | null
  status: 'active' | 'returned' | 'overdue'
  renewals: number
}

export interface Fine {
  id: number
  loan_id: number
  amount: string
  reason: string
  status: 'pending' | 'paid' | 'waived'
  paid_at: string | null
}

export interface Reservation {
  id: number
  member_id: number
  book: { id: number; title: string }
  status: 'pending' | 'fulfilled' | 'cancelled' | 'expired'
  expires_at: string | null
}

let counter = 0
function uniqueSuffix(): string {
  counter += 1
  return `${Date.now()}-${counter}`
}

/** A date the given number of days from today, as YYYY-MM-DD. */
export function dateFromToday(days: number): string {
  const date = new Date()
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

export class LibraryApi {
  private staffToken = ''

  constructor(private readonly request: APIRequestContext) {}

  private async json<T>(response: APIResponse, what: string): Promise<T> {
    expect(response.ok(), `${what}: HTTP ${response.status()} ${await response.text()}`).toBe(true)
    return (await response.json()) as T
  }

  private auth(token: string) {
    return { Authorization: `Bearer ${token}` }
  }

  private async login(email: string, password: string): Promise<string> {
    const response = await this.request.post(`${API}/api/v1/auth/login`, {
      form: { username: email, password },
    })
    const body = await this.json<{ access_token: string }>(response, `log in as ${email}`)
    return body.access_token
  }

  private async asStaff() {
    this.staffToken ||= await this.login(LIBRARIAN.email, LIBRARIAN.password)
    return this.auth(this.staffToken)
  }

  async createMember(options: { membershipExpiresAt?: string } = {}): Promise<TestMember> {
    const suffix = uniqueSuffix()
    const email = `e2e-${suffix}@library.dev`
    const response = await this.request.post(`${API}/api/v1/members`, {
      headers: await this.asStaff(),
      data: {
        email,
        full_name: `E2E Member ${suffix}`,
        password: TEST_PASSWORD,
        membership_expires_at: options.membershipExpiresAt ?? null,
      },
    })
    const member = await this.json<{ id: number }>(response, 'create a member')
    return {
      id: member.id,
      email,
      password: TEST_PASSWORD,
      token: await this.login(email, TEST_PASSWORD),
    }
  }

  /** A new title with exactly one copy. */
  async createBookWithOneCopy(): Promise<TestBook> {
    const suffix = uniqueSuffix()
    const title = `E2E Book ${suffix}`
    const headers = await this.asStaff()

    const branches = await this.json<{ items: { id: number }[] }>(
      await this.request.get(`${API}/api/v1/branches?size=1`, { headers }),
      'list branches',
    )
    expect(branches.items.length, 'seed the demo data first').toBeGreaterThan(0)

    const book = await this.json<{ id: number }>(
      await this.request.post(`${API}/api/v1/books`, {
        headers,
        data: { isbn: `E${suffix.replace('-', '')}`.slice(0, 20), title },
      }),
      'create a book',
    )
    await this.json(
      await this.request.post(`${API}/api/v1/books/${book.id}/copies`, {
        headers,
        data: {
          book_id: book.id,
          branch_id: branches.items[0].id,
          inventory_code: `E2E-${suffix}`,
        },
      }),
      'create a copy',
    )
    return { id: book.id, title }
  }

  async borrow(member: TestMember, book: TestBook): Promise<Loan> {
    const response = await this.request.post(`${API}/api/v1/loans`, {
      headers: this.auth(member.token),
      data: { book_id: book.id },
    })
    return this.json<Loan>(response, `borrow ${book.title}`)
  }

  async returnLoan(loan: Loan): Promise<Loan> {
    const response = await this.request.post(`${API}/api/v1/loans/${loan.id}/return`, {
      headers: await this.asStaff(),
    })
    return this.json<Loan>(response, `return loan ${loan.id}`)
  }

  async reserve(member: TestMember, book: TestBook): Promise<Reservation> {
    const response = await this.request.post(`${API}/api/v1/reservations`, {
      headers: this.auth(member.token),
      data: { book_id: book.id },
    })
    return this.json<Reservation>(response, `reserve ${book.title}`)
  }

  async loansOf(member: TestMember): Promise<Loan[]> {
    const response = await this.request.get(`${API}/api/v1/loans?size=100`, {
      headers: this.auth(member.token),
    })
    return (await this.json<{ items: Loan[] }>(response, 'list loans')).items
  }

  async reservationsOf(member: TestMember): Promise<Reservation[]> {
    const response = await this.request.get(`${API}/api/v1/reservations?size=100`, {
      headers: this.auth(member.token),
    })
    return (await this.json<{ items: Reservation[] }>(response, 'list reservations')).items
  }

  async finesOf(member: TestMember): Promise<Fine[]> {
    const response = await this.request.get(`${API}/api/v1/fines?size=100`, {
      headers: this.auth(member.token),
    })
    return (await this.json<{ items: Fine[] }>(response, 'list fines')).items
  }

  async payFine(fine: Fine): Promise<Fine> {
    const response = await this.request.post(`${API}/api/v1/fines/${fine.id}/pay`, {
      headers: await this.asStaff(),
    })
    return this.json<Fine>(response, `pay fine ${fine.id}`)
  }

  /** The HTTP status when a member tries to pay a fine, which only staff may do. */
  async payFineStatusAs(member: TestMember, fine: Fine): Promise<number> {
    const response = await this.request.post(`${API}/api/v1/fines/${fine.id}/pay`, {
      headers: this.auth(member.token),
    })
    return response.status()
  }

  /** The HTTP status when the librarian tries to waive a fine, which only an admin may do. */
  async waiveFineStatusAsLibrarian(fine: Fine): Promise<number> {
    const response = await this.request.post(`${API}/api/v1/fines/${fine.id}/waive`, {
      headers: await this.asStaff(),
    })
    return response.status()
  }

  async availableCopies(book: TestBook): Promise<number> {
    const response = await this.request.get(`${API}/api/v1/books/${book.id}`)
    return (await this.json<{ available_copies: number }>(response, 'read the book'))
      .available_copies
  }
}
