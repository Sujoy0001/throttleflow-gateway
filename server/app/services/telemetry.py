import asyncio
import logging
from sqlalchemy import insert
from app.database import SessionLocal
from app.models import RequestLog

log = logging.getLogger("telemetry")
queue: asyncio.Queue = asyncio.Queue(maxsize=50_000)
dropped = 0
BATCH_SIZE = 500


async def record_request(entry: dict) -> None:
    """Called from a FastAPI background task: must be instant and never raise."""
    global dropped
    
    try:
        queue.put_nowait(entry)
    except asyncio.QueueFull:
        dropped += 1
        if dropped % 1000 == 1:
            log.warning("telemetry queue full; dropped=%d", dropped)
    
async def flusher(stop: asyncio.Event) -> None:
    """Drain the queue in batches until told to stop (then flush what is left)."""
    while not stop.is_set() or not queue.empty():
        try:
            batch = [await asyncio.wait_for(queue.get(), timeout=1.0)]
        except asyncio.TimeoutError:
            continue
        
        while len(batch) < BATCH_SIZE and not queue.empty():
            batch.append(queue.get_nowait())
            try:
                async with SessionLocal() as session:
                    await session.execute(insert(RequestLog), batch)
                    await session.commit()
            except Exception:
                log.exception("failed to write %d telemetry rows", len(batch))