import asyncio
import uuid
import redis.asyncio as redis

from app.services.rate_limiter import SlidingWindowLimiter

async def test_never_exceeds_limit_under_concurrency():
    client = redis.from_url("redis://localhost:6379/1", decode_responses=True, max_connections=600)
    limiter = SlidingWindowLimiter(client)
    key = f"test:{uuid.uuid4().hex}"
    try:
        results = await asyncio.gather(*[limiter._check(key, 100, 60) for _ in range(500)])
        assert sum(r.allowed for r in results) == 100 # exactly the limit
        assert all(r.retry_after_ms > 0 for r in results if not r.allowed)
    finally:
        await client.delete(key)
        await client.aclose()
        
        
async def test_window_slides():
    client = redis.from_url("redis://localhost:6379/1", decode_responses=True, max_connections=600)
    limiter = SlidingWindowLimiter(client)
    key = f"test:{uuid.uuid4().hex}"
    try:
        assert (await limiter._check(key, 2, 1)).allowed # 1-second window
        assert (await limiter._check(key, 2, 1)).allowed
        assert not (await limiter._check(key, 2, 1)).allowed
        await asyncio.sleep(1.1)
        assert (await limiter._check(key, 2, 1)).allowed # old entries slid out
    finally:
        await client.delete(key)
        await client.aclose()