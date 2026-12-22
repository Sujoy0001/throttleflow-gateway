from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.routers.admin import require_admin


router = APIRouter(prefix="/admin/analytics", tags=["analytics"], dependencies=[Depends(require_admin)])


SUMMARY_SQL = text("""
SELECT count(*) AS total,
    count(*) FILTER (WHERE throttled) AS throttled,
    count(*) FILTER (WHERE status_code >= 500) AS errors,
    coalesce(percentile_cont(0.50) WITHIN GROUP (ORDER BY latency_ms), 0) AS p50,
    coalesce(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms), 0) AS p95,
    coalesce(percentile_cont(0.99) WITHIN GROUP (ORDER BY latency_ms), 0) AS p99
FROM request_logs
WHERE created_at >= now() - make_interval(mins => CAST(:minutes AS int))
""")

SERIES_SQL = text("""
SELECT date_trunc('minute', created_at) AS bucket,
    count(*) AS requests,
    count(*) FILTER (WHERE throttled) AS throttled,
    count(*) FILTER (WHERE status_code >= 500) AS errors,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95,
    percentile_cont(0.99) WITHIN GROUP (ORDER BY latency_ms) AS p99
FROM request_logs
WHERE created_at >= now() - make_interval(mins => CAST(:minutes AS int))
GROUP BY 1 ORDER BY 1
""")


@router.get("/summary")
async def summary(minutes: int = Query(60, ge=1, le=1440),
    session: AsyncSession = Depends(get_session)):
    row = (await session.execute(SUMMARY_SQL, {"minutes": minutes})).mappings().one()
    total = row["total"]
    return {
        "window_minutes": minutes,
        "total_requests": total,
        "avg_rps": round(total / (minutes * 60), 2),
        "throttled": row["throttled"],
        "errors": row["errors"],
        "error_rate": round(row["errors"] / total, 4) if total else 0.0,
        "p50_ms": round(float(row["p50"]), 2),
        "p95_ms": round(float(row["p95"]), 2),
        "p99_ms": round(float(row["p99"]), 2),
    }
    
    
@router.get("/timeseries")
async def timeseries(minutes: int = Query(60, ge=1, le=1440),
    session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(SERIES_SQL, {"minutes": minutes})).mappings().all()
    return [{
        "bucket": r["bucket"].isoformat(),
        "rps": round(r["requests"] / 60, 2),
        "throttled": r["throttled"],
        "errors": r["errors"],
        "p95_ms": round(float(r["p95"]), 2),
        "p99_ms": round(float(r["p99"]), 2),
    } for r in rows]