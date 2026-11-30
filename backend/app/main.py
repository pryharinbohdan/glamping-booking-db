import time
import uuid

from fastapi import FastAPI, Request, Response

from app.api.v1.health import router as health_router
from app.core.config import get_settings
from app.core.logging import request_id_ctx, setup_logging, user_id_ctx

settings = get_settings()
logger = setup_logging()

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
)


def _extract_client_ip(request: Request) -> str | None:
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next) -> Response:
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    req_token = request_id_ctx.set(req_id)
    usr_token = user_id_ctx.set(None)
    start = time.perf_counter()
    status_code = 500
    ip = _extract_client_ip(request)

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
                "user_id": user_id_ctx.get(),
            },
        )
        request_id_ctx.reset(req_token)
        user_id_ctx.reset(usr_token)


app.include_router(health_router, prefix="/api/v1")
