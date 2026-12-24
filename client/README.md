# ThrottleFlow dashboard

The Next.js dashboard provides gateway analytics and API-key management. The
backend URL is configured on the server and the admin bearer token is entered
at sign-in; it is held in page memory only and is not part of the client bundle.

## Local development

```powershell
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open <http://localhost:3000>. Set `GATEWAY_API_URL` to the FastAPI server URL
if it is not running at `http://127.0.0.1:8000`. Enter the backend's
`ADMIN_API_KEY` when prompted.

## Production

```powershell
npm run build
npm start
```

The included Dockerfile builds a standalone production image. From the
repository root, `docker compose up --build` starts the dashboard with the
gateway dependency stack.

## Project structure

- `src/app`: App Router pages and API route handlers.
- `src/components`: Dashboard UI.
- `src/lib`: Shared data types and server-only gateway integration.
