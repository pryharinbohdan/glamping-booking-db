from fastapi import APIRouter
from fastapi.responses import JSONResponse
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> JSONResponse:
    settings = get_settings()
    checks = {"postgres": "error", "redis": "error"}

    engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=False)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception:
        checks["postgres"] = "error"
    finally:
        await engine.dispose()

    redis_client = redis_from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
    try:
        pong = await redis_client.ping()
        checks["redis"] = "ok" if pong else "error"
    except Exception:
        checks["redis"] = "error"
    finally:
        await redis_client.aclose()

    is_healthy = checks["postgres"] == "ok" and checks["redis"] == "ok"
    status_code = 200 if is_healthy else 503
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ok" if is_healthy else "degraded",
            "checks": checks,
        },
    )
