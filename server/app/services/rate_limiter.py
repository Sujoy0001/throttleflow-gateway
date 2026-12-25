import time
import uuid
from dataclasses import dataclass
from math import ceil
from fastapi import HTTPException
from redis.exceptions import RedisError
from app.config import settings
from app.redis_client import redis_client

# KEYS[1] = sorted-set key | ARGV[1] = window ms | ARGV[2] = limit | ARGV[3] = unique member
# Returns {allowed (1/0), remaining, retry_after_ms}

SLIDING_WINDOW_LUA = """
    local t = redis.call('TIME')
    local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
    local window = tonumber(ARGV[1])
    local limit = tonumber(ARGV[2])

    redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now - window)
    local count = redis.call('ZCARD', KEYS[1])

    if count < limit then
        redis.call('ZADD', KEYS[1], now, ARGV[3])
        redis.call('PEXPIRE', KEYS[1], window)
        return {1, limit - count - 1, 0}
    end

    local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
    local retry = window - (now - tonumber(oldest[2]))
    if retry < 1 then retry = 1 end
    return {0, 0, retry}
"""

@dataclass
class RateResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after_ms: int
    reset_epoch: int
    
    
class SlidingWindowLimiter:
    def __init__(self, client):
        self._script = client.register_script(SLIDING_WINDOW_LUA)
        
    async def _check(self, key: str, limit: int, window_s: int) -> RateResult:
        allowed, remaining, retry_ms = await self._script(keys=[key], args=[window_s * 1000, limit, uuid.uuid4().hex])
        reset = int(time.time()) + (window_s if allowed else ceil(retry_ms / 1000))
        return RateResult(bool(allowed), limit, int(remaining), int(retry_ms), reset)
    
    async def check_all(self, info) -> RateResult:
        """Check the per-minute window, then the optional per-hour window."""
        try:
            minute = await self._check(f"rl:{info.id}:m", info.per_minute, 60)
            if not minute.allowed or info.per_hour is None:
                return minute
            hour = await self._check(f"rl:{info.id}:h", info.per_hour, 3600)
            return hour if not hour.allowed else minute
        except RedisError:
            if settings.fail_open:
                return RateResult(True, info.per_minute, info.per_minute, 0, int(time.time()) + 60)
        raise HTTPException(status_code=503, detail="Rate limiter unavailable")
    
    
limiter = SlidingWindowLimiter(redis_client)
