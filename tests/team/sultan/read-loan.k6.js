import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const failures = new Rate('unexpected_failure');
const base = __ENV.BASE_URL || 'http://127.0.0.1:18039';
if (!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(base)) {
  throw new Error('Use a loopback test API with synthetic data.');
}

export const options = {
  scenarios: {
    readLoan: {
      executor: 'constant-vus',
      vus: Number(__ENV.VUS),
      duration: '65s',
      gracefulStop: '0s',
    },
  },
  thresholds: { 'http_req_duration{name:read_loan}': ['p(95)<=500'], unexpected_failure: ['rate<0.01'] },
  summaryTrendStats: ['count', 'avg', 'med', 'p(95)', 'max'],
};

export function setup() {
  const login = http.post(`${base}/api/v1/auth/login`, {
    username: 'perf@sample.org', password: 'test-circulation-123',
  });
  if (login.status !== 200) throw new Error(`Synthetic account login failed: ${login.status}`);
  return { token: login.json('access_token'), loan: Number(__ENV.LOAN_ID) };
}

function matchesLoan(response, loan) {
  if (response.status !== 200) return false;
  try {
    const body = response.json();
    return body?.id === loan && body?.status === 'active';
  } catch {
    return false;
  }
}

export default function ({ token, loan }) {
  const response = http.get(`${base}/api/v1/loans/${loan}`, {
    headers: { Authorization: `Bearer ${token}` },
    tags: { name: 'read_loan' },
  });
  const valid = check(response, {
    '200 with the seeded active loan': (r) => matchesLoan(r, loan),
  });
  failures.add(!valid);
  sleep(0.1);
}

export function handleSummary(data) {
  // k6 exposes setup_data, which contains the synthetic bearer token.
  delete data.setup_data;
  return {
    stdout: JSON.stringify(data, null, 2) + '\n',
    ...(__ENV.SUMMARY ? { [__ENV.SUMMARY]: JSON.stringify(data, null, 2) } : {}),
  };
}
