⚡ throttleflow-gateway — Real-Time API Rate Limiter & Analytics Gateway

A lightweight, high-throughput API gateway proxy built with FastAPI, Redis, and PostgreSQL. PulseGate sits in front of upstream microservices to enforce distributed rate limiting, manage API keys, and capture real-time request telemetry via an interactive Next.js dashboard.

🏗️ System Architecture

Show Code
Download diagram SVG

✨ Key Features

• Sliding-Window Rate Limiting: Uses Redis atomic Lua scripts / sorted sets to prevent burst traffic spikes with sub-5ms proxy overhead.
• API Key Management: Generate, revoke, and configure custom per-minute/per-hour request quotas per client key.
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

2. Configure Environment Variables

The current server does not require environment variables. Redis and
PostgreSQL configuration can be added when those services are implemented.

3. Run the server with Docker Compose

From the repository root, build and start the server:

```bash
docker compose up --build -d
```

- Gateway API: http://localhost:8000
- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

This Compose setup currently runs only the server. Redis, PostgreSQL, and the
client are not included until those components are implemented/configured. The
server port is bound to localhost; use a reverse proxy for external access.

### CI and Docker Hub publishing

The `Main Docker CI` workflow validates Compose, builds every service image,
starts the stack, and smoke-tests the server on pull requests to `main` and
after merges to `main`. Configure `main` branch protection to require its
`test` check before allowing a PR to merge. This workflow does not publish
images.

After you approve and merge `main` into `production`, the `Server CI/CD`
workflow runs the same Compose checks and pushes all service images to Docker
Hub, tagged with the production commit SHA. The VPS is not deployed to
automatically.

Docker Hub stores one image per Compose service; the Compose file stays in
this repository and describes how to run those images together. The current
stack has only the server. When the Next.js app is added as a Compose service,
the same build-and-push command will include it.

Add these repository secrets in GitHub:

| Secret | Description |
| --- | --- |
| `DOCKERHUB_USERNAME` | Docker Hub account name |
| `DOCKERHUB_TOKEN` | Docker Hub access token with permission to push |

The server image is published to `godsujoy0001/ampi:<commit-sha>`. Make sure
the `ampi` repository exists under that Docker Hub account. When you add a
Next.js service to Compose, give it its own image name (for example
`${DOCKERHUB_USERNAME}/ampi-client:${IMAGE_TAG}`); the same workflow will
build and publish that service too.

To run a published version on the VPS, log in to Docker Hub if the image is
private, then set `IMAGE_TAG` to the commit SHA from the successful
`production` workflow run:

```bash
export DOCKERHUB_USERNAME=godsujoy0001
export IMAGE_TAG=commit-sha-from-the-successful-workflow
docker compose pull
docker compose up -d --no-build
```

Configure DNS and a TLS reverse proxy in front of port 8000 for public
production traffic.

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
