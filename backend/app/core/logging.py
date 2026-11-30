from contextvars import ContextVar
from datetime import datetime
import json
import logging
import sys
from zoneinfo import ZoneInfo

from app.core.config import get_settings

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_ctx: ContextVar[int | None] = ContextVar("user_id", default=None)


class JsonFormatter(logging.Formatter):
    def __init__(self, tz_name: str = "Europe/Kyiv") -> None:
        super().__init__()
        self._tz = ZoneInfo(tz_name)

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(self._tz).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", request_id_ctx.get()),
            "method": getattr(record, "method", None),
            "path": getattr(record, "path", None),
            "status": getattr(record, "status", None),
            "duration_ms": getattr(record, "duration_ms", None),
            "ip": getattr(record, "ip", None),
            "user_id": getattr(record, "user_id", user_id_ctx.get()),
        }
        return json.dumps(payload, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    settings = get_settings()
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(tz_name=settings.TZ))

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Вимикаємо дубльовані access-логи uvicorn, оскільки запити логуються middleware у JSON
    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.handlers.clear()
    uvicorn_access.propagate = False
    uvicorn_access.disabled = True

    app_logger = logging.getLogger("app")
    app_logger.setLevel(level)
    return app_logger
