import asyncio
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.services import telemetry
from app.config import settings
from app.database import SessionLocal, engine
from app.redis_client import redis_client
from app.routers import admin, analytics, proxy


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(
        base_url=settings.upstream_base_url,
        timeout=httpx.Timeout(settings.upstream_timeout_seconds),
        limits=httpx.Limits(max_connections=200, max_keepalive_connections=100),
        follow_redirects=False,
    )
    stop = asyncio.Event()
    flusher_task = asyncio.create_task(telemetry.flusher(stop))
    yield
    stop.set()
    await flusher_task # flush remaining telemetry rows
    await app.state.http.aclose()
    await redis_client.aclose()
    await engine.dispose()
    
    
app = FastAPI(title="ThrottleFlow Gateway", version="1.0.0", lifespan=lifespan)

app.include_router(admin.router)
app.include_router(analytics.router)
app.include_router(proxy.router)

@app.get("/")
def root():
    return {"message" : "server is working..."}


@app.get("/health", tags=["ops"])
async def health():
    return {"status": "ok"}


@app.get("/ready", tags=["ops"])
async def ready():
    checks = {}
    try:
        await redis_client.ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "down"
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception:
        checks["postgres"] = "down"
    ok = all(v == "ok" for v in checks.values())
    return JSONResponse(status_code=200 if ok else 503, content=checks)