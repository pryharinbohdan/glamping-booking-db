from fastapi import APIRouter, Depends, Request, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db_session
from app.core.deps import get_current_user
from app.core.redis import get_redis
from app.core.security import clear_session_cookie, extract_client_ip, set_session_cookie
from app.models import User
from app.schemas.auth import LoginRequest, MessageResponse, RegisterRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> UserResponse:
    user, session_id = await AuthService.register_client(session, redis, settings, payload)
    request.state.user_id = user.id
    set_session_cookie(response, session_id, settings)
    return UserResponse.from_user(user)


@router.post("/login", response_model=UserResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> UserResponse:
    client_ip = extract_client_ip(request)
    user, session_id = await AuthService.login_user(session, redis, settings, payload, client_ip)
    request.state.user_id = user.id
    set_session_cookie(response, session_id, settings)
    return UserResponse.from_user(user)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    redis: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    session_id = request.cookies.get(settings.SESSION_COOKIE_NAME)
    await AuthService.logout_user(redis, session_id)
    clear_session_cookie(response, settings)
    return MessageResponse(message="Вихід виконано успішно.")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.from_user(current_user)
