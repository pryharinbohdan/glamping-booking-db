from fastapi import Depends, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.exceptions import AppException
from app.core.logging import user_id_ctx
from app.core.redis import get_redis
from app.core.security import get_session_user_id
from app.models import User
from app.repositories.user_repo import UserRepository


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> User:
    session_id = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not session_id:
        raise AppException(
            status_code=401,
            code="NOT_AUTHENTICATED",
            title="Потрібна авторизація",
            detail="Увійдіть у систему для доступу до цього ресурсу.",
        )

    user_id = await get_session_user_id(redis, session_id)
    if user_id is None:
        raise AppException(
            status_code=401,
            code="SESSION_EXPIRED",
            title="Сесія недійсна",
            detail="Сесія завершилася або не знайдена. Увійдіть знову.",
        )

    user = await UserRepository.get_by_id_with_role(session, user_id)
    if user is None:
        raise AppException(
            status_code=401,
            code="SESSION_INVALID",
            title="Сесія недійсна",
            detail="Користувача для цієї сесії не знайдено.",
        )

    if not user.is_active:
        raise AppException(
            status_code=403,
            code="ACCOUNT_DISABLED",
            title="Обліковий запис вимкнено",
            detail="Ваш обліковий запис деактивовано адміністратором.",
        )

    # Дублюємо у request.state, бо BaseHTTPMiddleware ізолює ContextVar у дочірній задачі.
    user_id_ctx.set(user.id)
    request.state.user_id = user.id
    return user


async def require_manager(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role.name != "manager":
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            title="Доступ заборонено",
            detail="Ця операція доступна лише для ролі менеджера.",
        )
    return current_user
