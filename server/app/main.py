import asyncio
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.redis_client import redis_client
from app.routers import admin, proxy
from app.services.telemetry import flusher


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(
        base_url=settings.upstream_base_url,
        timeout=settings.upstream_timeout_seconds,
    )
    stop_flusher = asyncio.Event()
    flusher_task = asyncio.create_task(flusher(stop_flusher))
    try:
        yield
    finally:
        stop_flusher.set()
        try:
            await flusher_task
        finally:
            await app.state.http.aclose()
            await redis_client.aclose()
            await engine.dispose()


app = FastAPI(title="ThrottleFlow Gateway", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router)
app.include_router(proxy.router)


@app.get("/")
def root():
    return {"message" : "Server is working..."}


@app.get("/health")
async def health():
    return {"status": "ok"}