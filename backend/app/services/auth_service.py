from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppException
from app.core.logging import user_id_ctx
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_session,
    delete_session,
    ensure_ip_not_banned,
    hash_password,
    record_failed_login,
    reset_failed_logins,
    verify_password,
)
from app.models import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    @staticmethod
    async def register_client(
        session: AsyncSession,
        redis: Redis,
        settings: Settings,
        payload: RegisterRequest,
    ) -> tuple[User, str]:
        existing = await UserRepository.get_by_email_with_role(session, payload.email)
        if existing is not None:
            raise AppException(
                status_code=409,
                code="EMAIL_ALREADY_EXISTS",
                title="Користувач уже існує",
                detail="Обліковий запис із такою електронною поштою вже зареєстровано.",
            )

        # Публічна реєстрація завжди призначає виключно роль client (D-006).
        client_role = await UserRepository.get_role_by_name(session, "client")
        if client_role is None:
            raise AppException(
                status_code=500,
                code="ROLE_NOT_INITIALIZED",
                title="Роль не ініціалізовано",
                detail="Системна роль 'client' відсутня у базі даних.",
            )

        user = await UserRepository.create_user(
            session,
            role=client_role,
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            phone=payload.phone,
        )
        # Створюємо сесію до commit(): якщо Redis недоступний, користувач не збережеться без сесії.
        session_id = await create_session(redis, user.id, settings.SESSION_TTL_SECONDS)
        await session.commit()
        # Повторне завантаження із selectinload гарантує наявність і created_at, і user.role без MissingGreenlet.
        loaded_user = await UserRepository.get_by_id_with_role(session, user.id)
        if loaded_user is None:
            raise AppException(
                status_code=500,
                code="USER_LOAD_FAILED",
                title="Помилка завантаження профілю",
                detail="Не вдалося завантажити створений обліковий запис.",
            )
        user_id_ctx.set(loaded_user.id)
        return loaded_user, session_id

    @staticmethod
    async def login_user(
        session: AsyncSession,
        redis: Redis,
        settings: Settings,
        payload: LoginRequest,
        client_ip: str,
    ) -> tuple[User, str]:
        await ensure_ip_not_banned(redis, client_ip, settings)

        user = await UserRepository.get_by_email_with_role(session, payload.email)
        if user is None:
            verify_password(payload.password, DUMMY_PASSWORD_HASH)
            await record_failed_login(redis, client_ip, settings)
            raise AppException(
                status_code=401,
                code="INVALID_CREDENTIALS",
                title="Помилка автентифікації",
                detail="Невірний email або пароль.",
            )

        if not verify_password(payload.password, user.password_hash):
            await record_failed_login(redis, client_ip, settings)
            raise AppException(
                status_code=401,
                code="INVALID_CREDENTIALS",
                title="Помилка автентифікації",
                detail="Невірний email або пароль.",
            )

        if not user.is_active:
            raise AppException(
                status_code=403,
                code="ACCOUNT_DISABLED",
                title="Обліковий запис вимкнено",
                detail="Ваш обліковий запис деактивовано адміністратором.",
            )

        await reset_failed_logins(redis, client_ip)
        session_id = await create_session(redis, user.id, settings.SESSION_TTL_SECONDS)
        user_id_ctx.set(user.id)
        return user, session_id

    @staticmethod
    async def logout_user(redis: Redis, session_id: str | None) -> None:
        if session_id:
            await delete_session(redis, session_id)
