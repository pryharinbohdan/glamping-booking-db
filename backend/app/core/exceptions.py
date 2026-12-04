import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app")


class AppException(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        title: str,
        detail: str,
        error_type: str | None = None,
        errors: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.title = title
        self.detail = detail
        self.error_type = error_type or f"https://glamping.local/errors/{code.lower().replace('_', '-')}"
        self.errors = errors
        self.headers = headers


def _problem_response(
    *,
    request: Request,
    status_code: int,
    code: str,
    title: str,
    detail: str,
    error_type: str | None = None,
    errors: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload: dict[str, Any] = {
        "type": error_type or f"https://glamping.local/errors/{code.lower().replace('_', '-')}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": request.url.path,
        "code": code,
    }
    if errors is not None:
        payload["errors"] = errors

    return JSONResponse(
        status_code=status_code,
        content=payload,
        media_type="application/problem+json",
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        return _problem_response(
            request=request,
            status_code=exc.status_code,
            code=exc.code,
            title=exc.title,
            detail=exc.detail,
            error_type=exc.error_type,
            errors=exc.errors,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Очищуємо помилки Pydantic до примітивних рядків, щоб винятки у ctx не зламали JSON-серіалізацію.
        formatted_errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": str(err.get("msg", "Некоректне значення")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        return _problem_response(
            request=request,
            status_code=422,
            code="VALIDATION_ERROR",
            title="Помилка валідації даних",
            detail="Перевірте коректність переданих полів.",
            errors=formatted_errors,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _problem_response(
            request=request,
            status_code=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            title="Помилка HTTP-запиту",
            detail=str(exc.detail),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RedisError)
    async def handle_redis_error(request: Request, exc: RedisError) -> JSONResponse:
        # Fail-closed для маршрутів, що залежать від сесій або rate-limit (D-026).
        logger.error("redis_unavailable", extra={"path": request.url.path, "status": 503})
        return _problem_response(
            request=request,
            status_code=503,
            code="SERVICE_UNAVAILABLE",
            title="Сервіс сесій тимчасово недоступний",
            detail="Сховище сесій тимчасово недоступне. Спробуйте повторити запит пізніше.",
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_server_error", extra={"path": request.url.path, "status": 500})
        return _problem_response(
            request=request,
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            title="Внутрішня помилка сервера",
            detail="Виникла непередбачена помилка. Зверніться до адміністратора.",
        )
