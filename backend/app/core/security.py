import uuid

from fastapi import Request, Response
from pwdlib import PasswordHash
from redis.asyncio import Redis

from app.core.config import Settings
from app.core.exceptions import AppException

password_hasher = PasswordHash.recommended()
# Фіктивний Argon2id-хеш вирівнює час відповіді при неіснуючому email (захист від перебору акаунтів по часу).
DUMMY_PASSWORD_HASH = password_hasher.hash("dummy-timing-protection-password")


def hash_password(raw_password: str) -> str:
    return password_hasher.hash(raw_password)


def verify_password(raw_password: str, password_hash: str) -> bool:
    return password_hasher.verify(raw_password, password_hash)


def extract_client_ip(request: Request) -> str:
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _session_key(session_id: str) -> str:
    return f"session:{session_id}"


def _login_fail_key(client_ip: str) -> str:
    return f"login_fail:{client_ip}"


def _login_ban_key(client_ip: str) -> str:
    return f"login_ban:{client_ip}"


async def create_session(redis: Redis, user_id: int, ttl_seconds: int) -> str:
    session_id = str(uuid.uuid4())
    await redis.set(_session_key(session_id), str(user_id), ex=ttl_seconds)
    return session_id


async def get_session_user_id(redis: Redis, session_id: str) -> int | None:
    try:
        uuid.UUID(session_id)
    except ValueError:
        return None

    raw_user_id = await redis.get(_session_key(session_id))
    if raw_user_id is None:
        return None

    try:
        return int(raw_user_id)
    except ValueError:
        return None


async def delete_session(redis: Redis, session_id: str) -> None:
    try:
        uuid.UUID(session_id)
    except ValueError:
        return
    await redis.delete(_session_key(session_id))


def set_session_cookie(response: Response, session_id: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_id,
        max_age=settings.SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        path="/",
    )


def _should_rate_limit(client_ip: str, settings: Settings) -> bool:
    if not settings.RATE_LIMIT_ENABLED:
        return False
    return client_ip not in settings.rate_limit_whitelist_ips


async def ensure_ip_not_banned(redis: Redis, client_ip: str, settings: Settings) -> None:
    if not _should_rate_limit(client_ip, settings):
        return

    ban_ttl = await redis.ttl(_login_ban_key(client_ip))
    if ban_ttl > 0:
        raise AppException(
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
            title="Тимчасове блокування входу",
            detail=f"Забагато невдалих спроб входу. Повторіть спробу через {ban_ttl} с.",
            headers={"Retry-After": str(ban_ttl)},
        )


async def record_failed_login(redis: Redis, client_ip: str, settings: Settings) -> None:
    if not _should_rate_limit(client_ip, settings):
        return

    fail_key = _login_fail_key(client_ip)
    attempts = await redis.incr(fail_key)
    if attempts == 1 or await redis.ttl(fail_key) == -1:
        await redis.expire(fail_key, settings.LOGIN_FAIL_WINDOW_SECONDS)

    # Після 5-ї невдалої спроби в межах 60 с активуємо 5-хв бан; 6-й і наступні запити отримають 429 + Retry-After.
    if attempts >= settings.LOGIN_FAIL_LIMIT:
        await redis.set(_login_ban_key(client_ip), "1", ex=settings.LOGIN_BAN_SECONDS)
        await redis.delete(fail_key)


async def reset_failed_logins(redis: Redis, client_ip: str) -> None:
    await redis.delete(_login_fail_key(client_ip))
