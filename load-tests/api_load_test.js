import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const responseTime = new Trend('response_time');

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 100 }, // Ramp up to 100 users over 2 minutes
    { duration: '5m', target: 100 }, // Stay at 100 users for 5 minutes
    { duration: '2m', target: 200 }, // Ramp up to 200 users over 2 minutes
    { duration: '5m', target: 200 }, // Stay at 200 users for 5 minutes
    { duration: '2m', target: 0 },   // Ramp down to 0 users over 2 minutes
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests should be below 500ms
    http_req_failed: ['rate<0.1'],    // Error rate should be below 10%
    errors: ['rate<0.1'],             // Custom error rate below 10%
  },
};

// Base URL for the application
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Test data
const testUsers = [
  { username: 'testuser1', password: 'password123' },
  { username: 'testuser2', password: 'password123' },
  { username: 'testuser3', password: 'password123' },
];

export default function () {
  // Simulate user authentication
  const user = testUsers[Math.floor(Math.random() * testUsers.length)];

  // Login to get authentication token
  const loginPayload = {
    username: user.username,
    password: user.password,
  };

  const loginResponse = http.post(`${BASE_URL}/api/auth/login/`, JSON.stringify(loginPayload), {
    headers: {
      'Content-Type': 'application/json',
    },
  });

  const loginCheck = check(loginResponse, {
    'login status is 200': (r) => r.status === 200,
    'login response time < 500ms': (r) => r.timings.duration < 500,
  });

  if (!loginCheck) {
    errorRate.add(1);
    return;
  }

  const authToken = loginResponse.json().token;
  const headers = {
    'Authorization': `Bearer ${authToken}`,
    'Content-Type': 'application/json',
  };

  // API Load Testing Scenarios

  // 1. Portfolio API - Get user portfolio
  const portfolioResponse = http.get(`${BASE_URL}/api/portfolio/`, { headers });
  check(portfolioResponse, {
    'portfolio status is 200': (r) => r.status === 200,
    'portfolio response time < 300ms': (r) => r.timings.duration < 300,
  }) || errorRate.add(1);

  // 2. Analytics API - Get dashboard data
  const analyticsResponse = http.get(`${BASE_URL}/api/analytics/dashboard/`, { headers });
  check(analyticsResponse, {
    'analytics status is 200': (r) => r.status === 200,
    'analytics response time < 500ms': (r) => r.timings.duration < 500,
  }) || errorRate.add(1);

  // 3. Transactions API - Get transaction history
  const transactionsResponse = http.get(`${BASE_URL}/api/transactions/`, { headers });
  check(transactionsResponse, {
    'transactions status is 200': (r) => r.status === 200,
    'transactions response time < 300ms': (r) => r.timings.duration < 300,
  }) || errorRate.add(1);

  // 4. Staking API - Get staking information
  const stakingResponse = http.get(`${BASE_URL}/api/staking/`, { headers });
  check(stakingResponse, {
    'staking status is 200': (r) => r.status === 200,
    'staking response time < 300ms': (r) => r.timings.duration < 300,
  }) || errorRate.add(1);

  // 5. Simulate staking action (POST request)
  if (Math.random() < 0.3) { // 30% of users perform staking actions
    const stakePayload = {
      amount: Math.floor(Math.random() * 1000) + 100, // Random amount between 100-1100
      protocol: 'lido',
    };

    const stakeResponse = http.post(`${BASE_URL}/api/staking/stake/`, JSON.stringify(stakePayload), { headers });
    check(stakeResponse, {
      'stake status is 201': (r) => r.status === 201,
      'stake response time < 1000ms': (r) => r.timings.duration < 1000,
    }) || errorRate.add(1);
  }

  // 6. Governance API - Get proposals
  const governanceResponse = http.get(`${BASE_URL}/api/governance/proposals/`, { headers });
  check(governanceResponse, {
    'governance status is 200': (r) => r.status === 200,
    'governance response time < 300ms': (r) => r.timings.duration < 300,
  }) || errorRate.add(1);

  // 7. Simulate voting action (POST request)
  if (Math.random() < 0.2) { // 20% of users vote
    const votePayload = {
      proposal_id: Math.floor(Math.random() * 5) + 1, // Random proposal ID
      vote: Math.random() < 0.5 ? 'yes' : 'no',
    };

    const voteResponse = http.post(`${BASE_URL}/api/governance/vote/`, JSON.stringify(votePayload), { headers });
    check(voteResponse, {
      'vote status is 201': (r) => r.status === 201,
      'vote response time < 800ms': (r) => r.timings.duration < 800,
    }) || errorRate.add(1);
  }

  // Record response time for custom metrics
  responseTime.add(portfolioResponse.timings.duration);

  // Simulate user think time
  sleep(Math.random() * 3 + 1); // Random sleep between 1-4 seconds
}