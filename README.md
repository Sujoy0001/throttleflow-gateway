⚡ throttleflow-gateway — Real-Time API Rate Limiter & Analytics Gateway

A lightweight, high-throughput API gateway proxy built with FastAPI, Redis, and PostgreSQL. PulseGate sits in front of upstream microservices to enforce distributed rate limiting, manage API keys, and capture real-time request telemetry via an interactive Next.js dashboard.

🏗️ System Architecture

Show Code
Download diagram SVG

✨ Key Features

• Sliding-Window Rate Limiting: Uses Redis atomic Lua scripts / sorted sets to prevent burst traffic spikes with sub-5ms proxy overhead.
• API Key Management: Generate, revoke, permanently delete, and configure custom per-minute/per-hour request quotas per client key.
• Non-Blocking Telemetry: Captures HTTP status codes, upstream latency, client IP, and throttled (429 Too Many Requests) events using FastAPI background tasks without slowing down client responses.
• Real-Time Analytics Dashboard: Visualizes requests per second (RPS), P95/P99 latency percentiles, and error rate spikes.
• Containerized Deployment: Fully Dockerized multi-service setup ready for local development or cloud deployment.

🛠️ Tech Stack

• Backend Proxy: Python 3.12, FastAPI, HTTPX (async reverse proxy)
• In-Memory Store: Redis (Rate limiting counters & key caching)
• Database: PostgreSQL, SQLAlchemy (Async), Alembic
• Frontend Dashboard: Next.js, TypeScript, Tailwind CSS, Recharts
• DevOps: Docker, Docker Compose, GitHub Actions

🚀 Getting Started


Prerequisites

• Docker Engine and Docker Compose
• Python 3.12+ (for local development without Docker)

1. Clone the Repository

bash
git clone https://github.com/yourusername/pulsegate-api-gateway.git
cd pulsegate-api-gateway
Use code with caution.

2. Start the local dependencies

The Compose stack contains PostgreSQL, Redis, a stand-in upstream service, the
FastAPI server, and the Next.js dashboard. Start it from the repository root:

```bash
Use `DELETE /admin/keys/{key_id}` to revoke a key without deleting its record.
Use `DELETE /admin/keys/{key_id}/permanent` to permanently delete the key;
existing request logs are retained with their key reference cleared.bash
docker compose up --build -d
docker compose ps
curl http://localhost:9000/get
```

Open the dashboard at http://localhost:3000. The backend is available at
http://localhost:8000, with its health check at `/health` and interactive API
docs at `/docs`. The dashboard asks for the backend's `ADMIN_API_KEY`; configure
a strong value in `server/.env` before deploying. For a fresh checkout, copy
`server/.env.example` to `server/.env` and set a unique secret.

For frontend-only development, follow [the client setup guide](client/README.md).

### Test the gateway with k6

The bounded smoke test sends traffic only to the local gateway: one virtual
user for 10 seconds, with a one-second pause between requests. Install k6 if it
is not already available, then run this in PowerShell:

```powershell
$secret = Read-Host -AsSecureString "Paste a gateway API key"
$credential = New-Object System.Net.NetworkCredential("", $secret)
$env:API_KEY = $credential.Password
$env:BASE_URL = "http://127.0.0.1:8001"
k6 run .\tests\k6\proxy.js
Remove-Item Env:\API_KEY
Remove-Item Env:\BASE_URL
Remove-Variable secret, credential
```

Use the gateway's mapped host port for `BASE_URL`. The test requires a valid
key created in the dashboard and checks for a successful proxied response and
rate-limit headers. Requests appear in the dashboard analytics and in
`docker compose logs -f server`.

### CI and Docker Hub publishing

The `Main Docker CI` workflow validates Compose, starts its dependency
services, then builds and smoke-tests the server separately on pull requests
to `main` and after merges to `main`. Configure `main` branch protection to
require its `test` check before allowing a PR to merge. This workflow does not
publish images.

After you approve and merge `main` into `production`, the `Server CI/CD`
workflow runs the same checks and pushes one image containing the API server
and dashboard to Docker Hub with both the production commit SHA and the
`latest` tag. The VPS is not deployed automatically.

The Compose file stays in this repository and pulls the combined app image by
default. Use `docker compose up --build` when you want to build it from your
checkout instead.

Add these repository secrets in GitHub:

| Secret | Description |
| --- | --- |
| `DOCKERHUB_USERNAME` | Docker Hub account name |
| `DOCKERHUB_TOKEN` | Docker Hub access token with permission to push |

The combined app image is published to `godsujoy0001/ampi:<commit-sha>` and
`godsujoy0001/ampi:latest`. Make the `ampi` Docker Hub repository public so
developers can pull it without logging in.

Pull the one image containing the frontend and backend with:

```powershell
docker pull godsujoy0001/ampi:latest
```

To start the full stack from a checkout, create the runtime env file and set a
unique admin key. Compose pulls the combined app image and starts Postgres and
Redis:

```powershell
Copy-Item server/.env.example server/.env
# Edit server/.env and replace ADMIN_API_KEY with a unique value
docker compose pull server
docker compose up -d
```

To pin a particular production build, set `IMAGE_TAG` to its commit SHA before
pulling and starting Compose. The single app image contains both frontend and
backend, and exposes ports 3000 and 8000. It still needs Postgres, Redis, and
runtime environment values, so use the Compose stack or provide those
dependencies when running it by itself.

```powershell
$env:IMAGE_TAG = "commit-sha-from-production-workflow"
docker compose pull server
docker compose up -d
Remove-Item Env:\IMAGE_TAG
```

📡 API Usage Example


1. Create an API Key

bash
curl -X POST http://localhost:8000/admin/keys \
  -H "Authorization: Bearer your_super_secret_admin_key" \
  -H "Content-Type: application/json" \
  -d '{
    "client_name": "mobile-app-prod",
    "rate_limit_per_minute": 60
  }'
Use code with caution.

2. Route Requests Through the Gateway

bash
curl -i -X GET http://localhost:8000/proxy/get \
  -H "X-API-Key: pg_live_98a76b54c321..."
Use code with caution.
Response Headers:
http
HTTP/1.1 200 OK
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 59
X-RateLimit-Reset: 1734021900
X-Proxy-Latency-Ms: 3.42
Use code with caution.

📊 Performance Benchmarks

Tested locally using wrk (4 threads, 100 concurrent connections for 30 seconds):
• Average Proxy Overhead: 2.8 ms
• Throughput: ~4,200 req/sec
• Throttling Accuracy: 99.98% under concurrent burst load

🗺️ Roadmap

• [ ] Circuit breaker pattern for failing upstream services
• [ ] Webhook alerts to Slack/Discord on 429 or 5xx threshold breaches
• [ ] Role-Based Access Control (RBAC) for multi-team dashboard access

📄 License

Distributed under the MIT License. See LICENSE for more information.
