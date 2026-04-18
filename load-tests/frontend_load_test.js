import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const pageLoadTime = new Trend('page_load_time');
const errorRate = new Rate('frontend_errors');

// Test configuration for frontend load testing
export const options = {
  stages: [
    { duration: '1m', target: 50 },  // Ramp up to 50 users over 1 minute
    { duration: '3m', target: 50 },  // Stay at 50 users for 3 minutes
    { duration: '1m', target: 100 }, // Ramp up to 100 users over 1 minute
    { duration: '3m', target: 100 }, // Stay at 100 users for 3 minutes
    { duration: '1m', target: 0 },   // Ramp down to 0 users over 1 minute
  ],
  thresholds: {
    http_req_duration: ['p(95)<1000'], // 95% of requests should be below 1000ms
    http_req_failed: ['rate<0.05'],    // Error rate should be below 5%
    frontend_errors: ['rate<0.05'],     // Frontend error rate below 5%
    page_load_time: ['p(95)<800'],      // 95% of page loads should be below 800ms
  },
};

// Base URL for the frontend application
const BASE_URL = __ENV.BASE_URL || 'http://localhost:3000';

// User agents to simulate different devices/browsers
const userAgents = [
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
  'Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Mobile/15E148 Safari/604.1',
  'Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36',
];

export default function () {
  const userAgent = userAgents[Math.floor(Math.random() * userAgents.length)];

  const params = {
    headers: {
      'User-Agent': userAgent,
    },
  };

  // 1. Load main dashboard page
  const startTime = new Date().getTime();
  const dashboardResponse = http.get(`${BASE_URL}/`, params);

  const loadTime = new Date().getTime() - startTime;
  pageLoadTime.add(loadTime);

  const dashboardCheck = check(dashboardResponse, {
    'dashboard page loads successfully': (r) => r.status === 200,
    'dashboard has correct content-type': (r) => r.headers['Content-Type'] && r.headers['Content-Type'].includes('text/html'),
    'dashboard load time < 1000ms': () => loadTime < 1000,
    'dashboard contains app title': (r) => r.body.includes('AfriYield') || r.body.includes('Dashboard'),
  });

  if (!dashboardCheck) {
    errorRate.add(1);
  }

  // Simulate user interactions with different pages
  const pages = ['/analytics', '/portfolio', '/staking', '/governance'];
  const randomPage = pages[Math.floor(Math.random() * pages.length)];

  // 2. Navigate to random page
  sleep(Math.random() * 2 + 1); // Random wait 1-3 seconds

  const pageStartTime = new Date().getTime();
  const pageResponse = http.get(`${BASE_URL}${randomPage}`, params);
  const pageLoadTimeValue = new Date().getTime() - pageStartTime;

  check(pageResponse, {
    'page loads successfully': (r) => r.status === 200,
    'page load time < 800ms': () => pageLoadTimeValue < 800,
    'page has correct content': (r) => r.body.length > 1000, // Basic content check
  }) || errorRate.add(1);

  // 3. Simulate API calls that frontend makes
  // Analytics data
  if (randomPage === '/analytics') {
    const analyticsApiResponse = http.get(`${BASE_URL.replace('3000', '8000')}/api/analytics/dashboard/`, {
      headers: {
        'User-Agent': userAgent,
        'Accept': 'application/json',
      },
    });

    check(analyticsApiResponse, {
      'analytics API responds': (r) => r.status === 200,
      'analytics API returns JSON': (r) => r.headers['Content-Type'] && r.headers['Content-Type'].includes('application/json'),
    }) || errorRate.add(1);
  }

  // Portfolio data
  if (randomPage === '/portfolio') {
    const portfolioApiResponse = http.get(`${BASE_URL.replace('3000', '8000')}/api/portfolio/`, {
      headers: {
        'User-Agent': userAgent,
        'Accept': 'application/json',
      },
    });

    check(portfolioApiResponse, {
      'portfolio API responds': (r) => r.status === 200,
      'portfolio API returns JSON': (r) => r.headers['Content-Type'] && r.headers['Content-Type'].includes('application/json'),
    }) || errorRate.add(1);
  }

  // 4. Simulate user actions (form submissions, button clicks)
  if (Math.random() < 0.3) { // 30% of users perform actions
    sleep(Math.random() * 2 + 1);

    // Simulate form submission (e.g., staking form)
    const formData = {
      amount: Math.floor(Math.random() * 1000) + 100,
      protocol: 'lido',
    };

    const actionResponse = http.post(`${BASE_URL.replace('3000', '8000')}/api/staking/stake/`, JSON.stringify(formData), {
      headers: {
        'User-Agent': userAgent,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    });

    check(actionResponse, {
      'action API responds': (r) => r.status === 201 || r.status === 200,
      'action completes within time': (r) => r.timings.duration < 1500,
    }) || errorRate.add(1);
  }

  // 5. Test static assets loading (CSS, JS, images)
  const assetUrls = [
    '/static/css/main.css',
    '/static/js/main.js',
    '/favicon.ico',
  ];

  assetUrls.forEach(assetUrl => {
    const assetResponse = http.get(`${BASE_URL}${assetUrl}`, params);
    check(assetResponse, {
      'asset loads successfully': (r) => r.status === 200,
      'asset has correct content-type': (r) => {
        if (assetUrl.endsWith('.css')) return r.headers['Content-Type'] && r.headers['Content-Type'].includes('text/css');
        if (assetUrl.endsWith('.js')) return r.headers['Content-Type'] && r.headers['Content-Type'].includes('javascript');
        if (assetUrl.endsWith('.ico')) return r.headers['Content-Type'] && r.headers['Content-Type'].includes('image');
        return true;
      },
    }) || errorRate.add(1);
  });

  // Simulate user session duration
  sleep(Math.random() * 5 + 2); // Random session time 2-7 seconds
}