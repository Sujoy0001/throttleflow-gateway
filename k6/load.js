import http from 'k6/http';
import { sleep, check } from 'k6';

const apiKey = "X-API_KEY";

if (!apiKey) {
  throw new Error('Set API_KEY to a valid gateway API key before running this test.');
}

export const options = {
  stages: [
    { duration: '30s', target: 50 },  // Ramp up to 50 virtual users
    { duration: '1m', target: 50 },   // Stay at 50 users for 1 minute
    { duration: '10s', target: 0 },   // Ramp down to 0
  ],
};

export default function () {
  const res = http.get('http://127.0.0.1:8000/proxy/users', {
    headers: { 'X-API-Key': apiKey },
  });
  check(res, { 'status was 200': (r) => r.status === 200 });
  sleep(1);
}


