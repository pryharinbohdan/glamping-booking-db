from contextlib import asynccontextmanager
import time
import uuid

from fastapi import FastAPI, Request, Response

from app.api.v1.auth import router as auth_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.catalog import router as catalog_router
from app.api.v1.health import router as health_router
from app.api.v1.manager_catalog import router as manager_catalog_router
from app.api.v1.manager_operations import router as manager_operations_router
from app.api.v1.payments import router as payments_router
from app.core.config import get_settings
from app.core.db import engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import request_id_ctx, setup_logging, user_id_ctx
from app.core.redis import close_redis, init_redis
from app.core.security import extract_client_ip

settings = get_settings()
logger = setup_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_redis()
    try:
        yield
    finally:
        await close_redis()
        await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

register_exception_handlers(app)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next) -> Response:
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    req_token = request_id_ctx.set(req_id)
    usr_token = user_id_ctx.set(None)
    start = time.perf_counter()
    status_code = 500
    ip = extract_client_ip(request)

    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = req_id
        return response
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "http_request",
            extra={
                "request_id": req_id,
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "duration_ms": duration_ms,
                "ip": ip,
                "user_id": getattr(request.state, "user_id", user_id_ctx.get()),
            },
        )
        request_id_ctx.reset(req_token)
        user_id_ctx.reset(usr_token)


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(manager_catalog_router, prefix="/api/v1")
app.include_router(bookings_router, prefix="/api/v1")
app.include_router(payments_router, prefix="/api/v1")
app.include_router(manager_operations_router, prefix="/api/v1")
