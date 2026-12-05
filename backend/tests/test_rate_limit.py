import httpx
import pytest

from app.core.config import Settings, get_settings
from app.main import app


@pytest.mark.asyncio
async def test_ip_ban_429_after_five_failures_and_isolation(
    api_client: httpx.AsyncClient,
) -> None:
    attacker_ip = "198.51.100.10"
    normal_ip = "198.51.100.20"

    for _ in range(5):
        res = await api_client.post(
            "/api/v1/auth/login",
            json={"email": "client1@example.com", "password": "WrongPassword!"},
            headers={"X-Real-IP": attacker_ip},
        )
        assert res.status_code == 401

    # 6-й запит (навіть із правильним паролем!) блокується 429 + Retry-After.
    banned = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "client1@example.com", "password": "Password123!"},
        headers={"X-Real-IP": attacker_ip},
    )
    assert banned.status_code == 429
    assert banned.json()["code"] == "RATE_LIMIT_EXCEEDED"
    assert int(banned.headers["Retry-After"]) > 0

    # Інший IP працює без обмежень.
    ok = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "client1@example.com", "password": "Password123!"},
        headers={"X-Real-IP": normal_ip},
    )
    assert ok.status_code == 200


@pytest.mark.asyncio
async def test_rate_limit_whitelist_bypasses_ban(api_client: httpx.AsyncClient) -> None:
    whitelisted_ip = "198.51.100.99"
    base_settings = get_settings()
    custom_settings = Settings(
        DATABASE_URL=base_settings.DATABASE_URL,
        REDIS_URL=base_settings.REDIS_URL,
        RATE_LIMIT_ENABLED=True,
        RATE_LIMIT_WHITELIST=whitelisted_ip,
    )
    app.dependency_overrides[get_settings] = lambda: custom_settings

    for _ in range(6):
        res = await api_client.post(
            "/api/v1/auth/login",
            json={"email": "client1@example.com", "password": "WrongPassword!"},
            headers={"X-Real-IP": whitelisted_ip},
        )
        assert res.status_code == 401

    ok = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "client1@example.com", "password": "Password123!"},
        headers={"X-Real-IP": whitelisted_ip},
    )
    assert ok.status_code == 200
