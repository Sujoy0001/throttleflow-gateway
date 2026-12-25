import hmac
from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_session
from app.models import ApiKey
from app.redis_client import redis_client
from app.schemas import KeyCreate, KeyCreated, KeyOut, KeyUpdate
from app.security import generate_api_key


def require_admin(authorization: str | None = Header(default=None)) -> None:
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not hmac.compare_digest(token.encode(), settings.admin_api_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid admin credentials")


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

async def _get_or_404(session: AsyncSession, key_id: UUID) -> ApiKey:
    row = await session.get(ApiKey, key_id)
    if row is None:
        raise HTTPException(404, "Key not found")
    return row


@router.post("/keys", response_model=KeyCreated, status_code=201)
async def create_key(body: KeyCreate, session: AsyncSession = Depends(get_session)):
    raw, prefix, key_hash = generate_api_key()
    row = ApiKey(client_name=body.client_name, key_prefix=prefix, key_hash=key_hash,
        rate_limit_per_minute=body.rate_limit_per_minute,
        rate_limit_per_hour=body.rate_limit_per_hour)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return KeyCreated(**KeyOut.model_validate(row).model_dump(), api_key=raw)


@router.get("/keys", response_model=list[KeyOut])
async def list_keys(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(ApiKey).order_by(ApiKey.created_at.desc()))
    return result.scalars().all()


@router.patch("/keys/{key_id}", response_model=KeyOut)
async def update_key(key_id: UUID, body: KeyUpdate, session: AsyncSession = Depends(get_session)):
    row = await _get_or_404(session, key_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    await session.commit()
    await redis_client.delete(f"apikey:{row.key_hash}") # new limits apply immediately
    return row


@router.delete("/keys/{key_id}", status_code=204)
async def revoke_key(key_id: UUID, session: AsyncSession = Depends(get_session)):
    row = await _get_or_404(session, key_id)
    row.is_active = False
    row.revoked_at = datetime.now(timezone.utc)
    await session.commit()
    await redis_client.delete(f"apikey:{row.key_hash}")


@router.delete("/keys/{key_id}/permanent", status_code=204)
async def permanently_delete_key(key_id: UUID, session: AsyncSession = Depends(get_session)):
    row = await _get_or_404(session, key_id)
    key_hash = row.key_hash
    await session.delete(row)
    await session.commit()
    await redis_client.delete(f"apikey:{key_hash}")