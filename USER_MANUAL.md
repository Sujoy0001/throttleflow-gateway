# ThrottleFlow Gateway User Manual

This guide covers starting the gateway, signing in to its dashboard, creating
client API keys, and sending requests through the proxy.

## What the gateway does

ThrottleFlow sits between your application and an upstream API. Your application
sends a request to the gateway with a client API key. The gateway checks the
key's rate limits, forwards allowed requests to the configured upstream, and
records traffic for the dashboard.

The gateway accepts `GET`, `POST`, `PUT`, `PATCH`, and `DELETE` requests under
`/proxy/`. It forwards the path after `/proxy/` to the upstream service.

## Start the gateway

You need Docker Engine with Docker Compose. Run these commands from the project
root.

### 1. Configure the gateway

Create the runtime environment file if you do not already have one:

```powershell
if (-not (Test-Path server/.env)) {
  Copy-Item server/.env.example server/.env
}
```

Open `server/.env` and set `ADMIN_API_KEY` to a private, hard-to-guess value.
You will enter this value when you sign in to the dashboard.

Choose the upstream service by setting `UPSTREAM_BASE_URL`:

- To use the demo service included in Compose, set it to
  `http://upstream:80`.
- To use an API running on your host machine, set it to
  `http://host.docker.internal:<port>` and replace `<port>` with that API's
  port.
- To use another service in the Compose network, use its Compose service name
  and port, such as `http://my-api:8080`.

The demo upstream returns request information; it is useful for checking that
proxying works, but it is not a business API.

### 2. Start the services

Build the application image from this checkout and start the full stack:

```powershell
docker compose up --build -d
```

Compose starts the dashboard, gateway, PostgreSQL, Redis, and demo upstream.
The default host addresses are:

| Service | Address |
| --- | --- |
| Dashboard | <http://127.0.0.1:3000> |
| Gateway API | <http://127.0.0.1:8000> |
| API reference | <http://127.0.0.1:8000/docs> |

The ports are bound to your own computer. Compose also supports changing them
with the `CLIENT_PORT` and `SERVER_PORT` environment variables.

### 3. Check service health

In PowerShell, check the gateway and its dependencies:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
docker compose ps
```

`/health` checks that the gateway process responds. `/ready` also checks its
PostgreSQL and Redis connections; both should report `ok` before you send
traffic.

## Sign in to the dashboard

1. Open <http://127.0.0.1:3000>.
2. Enter the `ADMIN_API_KEY` value from `server/.env`.
3. Select **Connect to gateway**.

The dashboard token stays in page memory and is cleared when you disconnect or
reload the page. Use **Disconnect** when you finish an admin session.

## Read traffic analytics

The **Overview** page has a time selector for the last hour or the last 24
hours. It displays:

- **Total requests** recorded in the selected period.
- **Average throughput**, in requests per second.
- **P95 latency**, with P50 and P99 values shown alongside it.
- **Rate limited** requests and the share of requests that returned server
  errors (HTTP 5xx).
- A chart of requests per second over time.

Select **Refresh** to load the latest recorded data. Analytics are recorded for
requests sent through `/proxy/`; direct calls to the upstream do not appear.

## Create and manage client API keys

Open the **API keys** section of the dashboard.

### Create a key

1. Enter a descriptive **Client name**, such as `mobile-app-prod`.
2. Set **Requests / min**.
3. Optionally set **Requests / hour**. Leave it blank for no hourly limit.
4. Select **Create key**.
5. Copy and securely save the displayed key before closing the notice.

The full secret is displayed only once. The list shows its prefix so you can
identify the key later, but it cannot reveal the full secret again. If it is
lost, create a replacement key and revoke the old one.

### Revoke or delete a key

- Select **Revoke** to disable an active key while keeping its record in the
  key list. Requests using it will be rejected.
- Select **Delete** to permanently remove the key record. This cannot be
  undone; existing request logs remain, with the deleted key association
  cleared.

The dashboard supports creating, revoking, and deleting keys. To change a
key's quota, use the admin API described below.

## Send a request through the gateway

Give the client the full API key from the one-time creation notice. The client
calls the gateway path corresponding to the upstream path and sends the key in
the `X-API-Key` header.

For example, with the included demo upstream, run:

```powershell
curl.exe -i "http://127.0.0.1:8000/proxy/" `
  -H "X-API-Key: pg_live_REPLACE_WITH_CLIENT_KEY"
```

If your upstream has an endpoint at `/v1/items`, call
`http://127.0.0.1:8000/proxy/v1/items`. The gateway forwards it to
`<UPSTREAM_BASE_URL>/v1/items`. Query parameters and normal request headers are
forwarded. The gateway's `X-API-Key` header is removed before forwarding.

For a JSON request, include the usual content type and body:

```powershell
curl.exe -i -X POST "http://127.0.0.1:8000/proxy/v1/items" `
  -H "X-API-Key: pg_live_REPLACE_WITH_CLIENT_KEY" `
  -H "Content-Type: application/json" `
  --data-raw '{"name":"sample item"}'
```

### Rate limit response headers

Allowed proxy responses include:

| Header | Meaning |
| --- | --- |
| `X-RateLimit-Limit` | Limit for the rate window reported by the gateway. |
| `X-RateLimit-Remaining` | Requests remaining in that window. |
| `X-RateLimit-Reset` | Unix time when the reported window is expected to reset. |
| `X-Proxy-Latency-Ms` | Time spent in the gateway, excluding upstream latency. |

When a key exceeds a limit, the gateway returns **HTTP 429** with a
`Retry-After` header. Wait at least that many seconds before retrying. The
gateway does not retry the request automatically. If the upstream times out,
the gateway returns **HTTP 504**; other upstream connection failures return
**HTTP 502**.

## Admin API

Admin endpoints require this header:

```text
Authorization: Bearer YOUR_ADMIN_API_KEY
```

The key is the `ADMIN_API_KEY` from `server/.env`. You can also explore the
endpoints and schemas at <http://127.0.0.1:8000/docs>.

| Method and path | Purpose |
| --- | --- |
| `GET /admin/keys` | List keys and their status, limits, and prefixes. |
| `POST /admin/keys` | Create a key. The full key is returned once. |
| `PATCH /admin/keys/{key_id}` | Change a key's limits. |
| `DELETE /admin/keys/{key_id}` | Revoke a key. |
| `DELETE /admin/keys/{key_id}/permanent` | Permanently delete a key record. |
| `GET /admin/analytics/summary?minutes=60` | Get a traffic summary for 1 to 1440 minutes. |
| `GET /admin/analytics/timeseries?minutes=60` | Get minute-bucket traffic data. |

Example: create a key with a minute and hourly limit:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/admin/keys" `
  -H "Authorization: Bearer YOUR_ADMIN_API_KEY" `
  -H "Content-Type: application/json" `
  --data-raw '{"client_name":"web-client","rate_limit_per_minute":60,"rate_limit_per_hour":3600}'
```

Save the `api_key` value from the response immediately. The other fields,
including `id`, can be used to identify and manage the key. To update a quota,
send only the fields you want to change:

```powershell
curl.exe -X PATCH "http://127.0.0.1:8000/admin/keys/KEY_ID" `
  -H "Authorization: Bearer YOUR_ADMIN_API_KEY" `
  -H "Content-Type: application/json" `
  --data-raw '{"rate_limit_per_minute":120,"rate_limit_per_hour":5000}'
```

Set `rate_limit_per_hour` to `null` in a PATCH request to remove the hourly
limit.

## Stop or restart the services

Stop the running containers while keeping the PostgreSQL data volume:

```powershell
docker compose down
```

Start them again with `docker compose up -d`. To inspect gateway logs while
troubleshooting, run `docker compose logs -f server` and press `Ctrl+C` to
return to the prompt.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Dashboard says the admin credentials are invalid. | Confirm the entered value matches `ADMIN_API_KEY` in `server/.env`, then restart the stack after changing the file. |
| `/ready` reports PostgreSQL or Redis as down. | Run `docker compose ps`, wait for dependencies to become healthy, and inspect `docker compose logs postgres redis server`. |
| Proxy responds with HTTP 401. | Check that the request includes the full active client key in `X-API-Key`. Admin credentials and client keys are different. |
| Proxy responds with HTTP 429. | Check `Retry-After`, reduce the client's request rate, or ask an admin to increase the key's quota. |
| Proxy responds with HTTP 502 or 504. | Check `UPSTREAM_BASE_URL`, confirm the upstream is running, and make sure the hostname and port can be reached from the gateway container. |
| Dashboard has no traffic data. | Send requests through `/proxy/`, then refresh after a short wait while telemetry is written. |

## Security and deployment notes

- Replace the example admin secret before using the dashboard and keep admin
  and client keys private.
- The sample Compose ports listen on `127.0.0.1`, which makes the stack
  reachable only from the local machine. If you expose it to a network, put it
  behind HTTPS and restrict access to the dashboard and admin API.
- The example environment sets `FAIL_OPEN=true`. If Redis is unavailable, the
  gateway then allows proxy traffic without enforcing rate limits. Set
  `FAIL_OPEN=false` if you prefer requests to fail with HTTP 503 while the
  limiter is unavailable.
