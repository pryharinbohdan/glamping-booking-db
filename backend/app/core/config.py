from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Glamping Booking API"
    DATABASE_URL: str = "postgresql+asyncpg://glamping_app:glamping_app_secret_change_me@postgres:5432/glamping_db"
    REDIS_URL: str = "redis://redis:6379/0"
    LOG_LEVEL: str = "INFO"
    TZ: str = "Europe/Kyiv"

    COOKIE_SECURE: bool = False
    SESSION_COOKIE_NAME: str = "glamping_session"
    SESSION_TTL_SECONDS: int = 86400

    RATE_LIMIT_ENABLED: bool = True
    # Зберігаємо рядком через кому, щоб порожнє значення в .env не ламало JSON-парсинг списків у pydantic-settings.
    RATE_LIMIT_WHITELIST: str = ""
    LOGIN_FAIL_LIMIT: int = 5
    LOGIN_FAIL_WINDOW_SECONDS: int = 60
    LOGIN_BAN_SECONDS: int = 300

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def rate_limit_whitelist_ips(self) -> set[str]:
        return {ip.strip() for ip in self.RATE_LIMIT_WHITELIST.split(",") if ip.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
