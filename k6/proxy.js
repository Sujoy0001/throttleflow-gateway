import http from "k6/http";
import { check, sleep } from "k6";

const baseUrl = (__ENV.BASE_URL || "http://127.0.0.1:8001").replace(/\/+$/, "");
const apiKey = __ENV.API_KEY;

if (!apiKey) {
  throw new Error("Set API_KEY to a valid gateway API key before running this test.");
}

export const options = {
  vus: 10,
  duration: "15s",
  thresholds: {
    checks: ["rate>0.95"],
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<1500"],
  },
};

export default function () {
  const response = http.get(`${baseUrl}/proxy/get`, {
    headers: { "X-API-Key": apiKey },
    tags: { name: "GET /proxy/get" },
  });

  check(response, {
    "proxy returns 200": (res) => res.status === 200,
    "rate-limit headers are present": (res) =>
      ["x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset"].every(
        (expected) =>
          Object.keys(res.headers).some(
            (header) => header.toLowerCase() === expected,
          ),
      ),
  });
}
