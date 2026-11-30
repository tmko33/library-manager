// Test setup that the API does not offer: making a loan overdue.
// It runs SQL in the local database container started by docker compose.
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'

const PROJECT_ROOT = resolve(__dirname, '../../../..')
const LOAN_PERIOD_DAYS = 14

/** Moves a loan into the past so that it is `daysLate` days overdue today. */
export function makeOverdue(loanId: number, daysLate: number): void {
  if (!Number.isInteger(loanId) || !Number.isInteger(daysLate)) {
    throw new Error('The loan id and the number of days must be whole numbers.')
  }
  const sql =
    `UPDATE loans SET loan_date = CURRENT_DATE - ${LOAN_PERIOD_DAYS + daysLate}, ` +
    `due_date = CURRENT_DATE - ${daysLate} WHERE id = ${loanId}`
  const fixtureContainer = process.env.SQE_E2E_FIXTURE_CONTAINER
  if (fixtureContainer && !/^sqe-area3-[a-z0-9-]+$/.test(fixtureContainer)) {
    throw new Error('Use a disposable sqe-area3 fixture container.')
  }
  const dockerArgs = fixtureContainer
    ? ['exec', fixtureContainer]
    : ['compose', 'exec', '-T', 'db']
  const output = execFileSync(
    'docker',
    [...dockerArgs, 'psql', '-U', 'postgres', '-d', fixtureContainer ? 'team_area3' : 'library',
      '-v', 'ON_ERROR_STOP=1', '-c', sql],
    { cwd: PROJECT_ROOT, encoding: 'utf8' },
  )
  if (!output.includes('UPDATE 1')) {
    throw new Error(`Loan ${loanId} was not made overdue: ${output}`)
  }
}
