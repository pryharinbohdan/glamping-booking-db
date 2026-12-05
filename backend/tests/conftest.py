from pathlib import Path
import sys

BACKEND_ROOT = str(Path(__file__).resolve().parents[1])
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from collections.abc import AsyncGenerator
import os
import subprocess

import httpx
from pwdlib import PasswordHash
import pytest
import pytest_asyncio
from redis.asyncio import Redis, from_url as redis_from_url
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Налаштовуємо тестове оточення ДО імпорту app.main, щоб не зачепити основну БД і Redis db=0.
TEST_OWNER_DB_URL = os.getenv(
    "TEST_OWNER_DATABASE_URL",
    "postgresql+asyncpg://glamping_owner:glamping_owner_secret_change_me@postgres:5432/glamping_test",
)
TEST_APP_DB_URL = os.getenv(
    "TEST_APP_DATABASE_URL",
    "postgresql+asyncpg://glamping_app:glamping_app_secret_change_me@postgres:5432/glamping_test",
)
TEST_REDIS_URL = os.getenv("TEST_REDIS_URL", "redis://redis:6379/1")
NGINX_BASE_URL = os.getenv("TEST_NGINX_URL", "http://nginx")
MAIN_OWNER_DB_URL = os.getenv(
    "MAIN_OWNER_DATABASE_URL",
    "postgresql+asyncpg://glamping_owner:glamping_owner_secret_change_me@postgres:5432/glamping_db",
)

os.environ["DATABASE_URL"] = TEST_APP_DB_URL
os.environ["MIGRATION_DATABASE_URL"] = TEST_OWNER_DB_URL
os.environ["REDIS_URL"] = TEST_REDIS_URL

from app.core.config import get_settings  

get_settings.cache_clear()

from app.core.db import get_db_session  
from app.core.redis import get_redis 
from app.main import app 

_hasher = PasswordHash.recommended()
MANAGER_PASSWORD_HASH = _hasher.hash("Manager123!")
CLIENT_PASSWORD_HASH = _hasher.hash("Password123!")


@pytest.fixture(scope="session", autouse=True)
def apply_test_migrations() -> None:
    env = dict(os.environ)
    env["MIGRATION_DATABASE_URL"] = TEST_OWNER_DB_URL
    env["DATABASE_URL"] = TEST_OWNER_DB_URL
    subprocess.run(["alembic", "upgrade", "head"], env=env, check=True)


async def _seed_baseline(session: AsyncSession) -> None:
    await session.execute(
        text(
            """
            INSERT INTO roles (name, description) VALUES
              ('client', 'Клієнт'),
              ('manager', 'Менеджер')
            """
        )
    )
    await session.execute(
        text(
            """
            INSERT INTO users (role_id, email, password_hash, full_name, phone, is_active) VALUES
              (2, 'manager@glamping.local', :mgr_hash, 'Адміністратор Комплексу', '+380501234567', true),
              (1, 'client1@example.com', :cli_hash, 'Клієнт Перший', '+380671111111', true),
              (1, 'client2@example.com', :cli_hash, 'Клієнт Другий', '+380672222222', true)
            """
        ),
        {"mgr_hash": MANAGER_PASSWORD_HASH, "cli_hash": CLIENT_PASSWORD_HASH},
    )
    await session.execute(
        text(
            """
            INSERT INTO locations (name, region, address, description, is_active) VALUES
              ('Сосновий Бір', 'Київська область', 'с. Лісове, 12', 'Лісова локація', true),
              ('Карпатська Поляна', 'Івано-Франківська область', 'смт Верховина, 4', 'Гірська локація', true)
            """
        )
    )
    await session.execute(
        text(
            """
            INSERT INTO categories (name, base_price_per_night, capacity, description, is_active) VALUES
              ('Сафарі-тент', 1800.00, 2, 'Двомісний тент', true),
              ('Геокупол', 2600.00, 2, 'Панорамний купол', true),
              ('Барнхаус', 3500.00, 4, 'Сімейний будинок', true)
            """
        )
    )
    await session.execute(
        text(
            """
            INSERT INTO units (location_id, category_id, name, description, image_path, is_active) VALUES
              (1, 1, 'Тент «Хвоя-1»', 'Опис 1', '/media/units/unit-1.svg', true),
              (1, 2, 'Купол «Зоряний»', 'Опис 2', '/media/units/unit-2.svg', true),
              (1, 3, 'Барнхаус «Озерний»', 'Опис 3', '/media/units/unit-3.svg', true),
              (2, 1, 'Тент «Полонина»', 'Опис 4', '/media/units/unit-4.svg', true),
              (2, 2, 'Купол «Говерла View»', 'Опис 5', '/media/units/unit-5.svg', true),
              (2, 3, 'Барнхаус «Смерека»', 'Опис 6', '/media/units/unit-6.svg', true)
            """
        )
    )


@pytest_asyncio.fixture(autouse=True)
async def clean_test_env() -> AsyncGenerator[None, None]:
    # NullPool гарантує відсутність залишкових зʼєднань між різними event loop тестів.
    owner_engine = create_async_engine(TEST_OWNER_DB_URL, poolclass=NullPool)
    owner_factory = async_sessionmaker(bind=owner_engine, class_=AsyncSession, expire_on_commit=False)

    async with owner_factory() as owner_session:
        await owner_session.execute(
            text(
                """
                TRUNCATE TABLE
                    booking_audit_logs,
                    payment_transactions,
                    booking_extra_services,
                    extra_services,
                    bookings,
                    units,
                    categories,
                    locations,
                    users,
                    roles
                RESTART IDENTITY CASCADE
                """
            )
        )
        await _seed_baseline(owner_session)
        await owner_session.commit()

    await owner_engine.dispose()

    redis_client = redis_from_url(TEST_REDIS_URL, encoding="utf-8", decode_responses=True)
    await redis_client.flushdb()
    await redis_client.aclose()

    app_engine = create_async_engine(TEST_APP_DB_URL, poolclass=NullPool)
    app_factory = async_sessionmaker(bind=app_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with app_factory() as session:
            yield session

    async def override_get_redis() -> AsyncGenerator[Redis, None]:
        client = redis_from_url(TEST_REDIS_URL, encoding="utf-8", decode_responses=True)
        try:
            yield client
        finally:
            await client.aclose()

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_redis] = override_get_redis

    try:
        yield
    finally:
        app.dependency_overrides.clear()
        await app_engine.dispose()


@pytest_asyncio.fixture
async def api_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


async def login_as(client: httpx.AsyncClient, email: str, password: str, ip: str = "10.99.0.1") -> None:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"X-Real-IP": ip},
    )
    assert res.status_code == 200, res.text
