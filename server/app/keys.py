import json
from dataclasses import asdict, dataclass
from redis.exceptions import RedisError
from sqlalchemy import select
from app.config import settings
from app.database import SessionLocal
from app.models import ApiKey
from app.redis_client import redis_client
from app.security import hash_key

@dataclass(frozen=True)
class KeyInfo:
    id: str
    client_name: str
    per_minute: int
    per_hour: int | None
 

async def _cache_get(key: str) -> str | None:
    try:
        value = await redis_client.get(key)
        if isinstance(value, bytes):
            return value.decode("utf-8")
        return value
    except RedisError:
        return None # treat a cache failure as a cache miss
    
async def _cache_set(key: str, value: str, ttl: int) -> None:
    try:
         await redis_client.set(key, value, ex=ttl)
    except RedisError:
        pass
    
async def lookup_key(raw_key: str) -> KeyInfo | None:
    key_hash = hash_key(raw_key)
    cache_key = f"apikey:{key_hash}"
    cached = await _cache_get(cache_key)
    if cached == "0": # negative cache hit: known-bad key
        return None
    if cached:
        return KeyInfo(**json.loads(cached))
    
    async with SessionLocal() as session:
        stmt = select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
        row = (await session.execute(stmt)).scalar_one_or_none()
        if row is None:
            await _cache_set(cache_key, "0", 30)
            return None
    
    info = KeyInfo(str(row.id), row.client_name, row.rate_limit_per_minute, row.rate_limit_per_hour)
    await _cache_set(cache_key, json.dumps(asdict(info)), settings.key_cache_ttl_seconds)
    return info
