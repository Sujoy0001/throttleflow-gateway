import time
from math import ceil
from uuid import UUID

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from app.keys import lookup_key
from app.services.rate_limiter import limiter
from app.services.telemetry import record_request

router = APIRouter(tags=["proxy"])

SKIP_REQ = {
    "host",
    "content-length",
    "connection",
    "keep-alive",
    "transfer-encoding",
    "te",
    "trailer",
    "upgrade",
    "proxy-authorization",
    "proxy-authenticate",
    "x-api-key",
}
SKIP_RESP = {
    "content-length",
    "content-encoding",
    "transfer-encoding",
    "connection",
    "keep-alive",
}


@router.api_route(
    "/proxy/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
)
async def proxy(path: str, request: Request, background: BackgroundTasks):
    t0 = time.perf_counter()

    raw_key = request.headers.get("x-api-key")
    if not raw_key:
        raise HTTPException(401, "Missing X-API-Key header")
    if ".." in path.split("/"):
        raise HTTPException(400, "Invalid path")

    info = await lookup_key(raw_key)
    if info is None:
        raise HTTPException(401, "Invalid or revoked API key")

    result = await limiter.check_all(info)
    rl_headers = {
        "X-RateLimit-Limit": str(result.limit),
        "X-RateLimit-Remaining": str(result.remaining),
        "X-RateLimit-Reset": str(result.reset_epoch),
    }
    base_log = {
        "api_key_id": UUID(info.id),
        "method": request.method,
        "path": "/" + path,
        "client_ip": request.client.host if request.client else None,
    }
    if not result.allowed:
        total_ms = (time.perf_counter() - t0) * 1000
        background.add_task(
            record_request,
            {
                **base_log,
                "status_code": 429,
                "latency_ms": total_ms,
                "upstream_latency_ms": None,
                "throttled": True,
            },
        )
        retry_after = max(1, ceil(result.retry_after_ms / 1000))
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={**rl_headers, "Retry-After": str(retry_after)},
        )

    client: httpx.AsyncClient = request.app.state.http
    fwd_headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in SKIP_REQ
    }
    body = await request.body()
    t_up = time.perf_counter()
    upstream = None
    try:
        upstream = await client.request(
            request.method,
            "/" + path,
            headers=fwd_headers,
            params=tuple(request.query_params.multi_items()),
            content=body,
        )
        status_code = upstream.status_code
    except httpx.TimeoutException:
        status_code = 504
    except httpx.HTTPError:
        status_code = 502

    up_ms = (time.perf_counter() - t_up) * 1000
    total_ms = (time.perf_counter() - t0) * 1000
    background.add_task(
        record_request,
        {
            **base_log,
            "status_code": status_code,
            "latency_ms": total_ms,
            "upstream_latency_ms": up_ms,
            "throttled": False,
        },
    )

    headers = {
        **rl_headers,
        "X-Proxy-Latency-Ms": f"{total_ms - up_ms:.2f}",
    }
    if upstream is None:
        detail = "Upstream timed out" if status_code == 504 else "Upstream request failed"
        return JSONResponse(
            status_code=status_code,
            content={"detail": detail},
            headers=headers,
        )

    headers.update(
        {
            key: value
            for key, value in upstream.headers.items()
            if key.lower() not in SKIP_RESP
        }
    )
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=headers,
    )