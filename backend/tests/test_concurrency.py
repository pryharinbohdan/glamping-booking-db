import asyncio
import time
import uuid

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import MAIN_OWNER_DB_URL, NGINX_BASE_URL, TEST_OWNER_DB_URL, login_as


@pytest.mark.asyncio
async def test_parallel_bookings_via_nginx_under_300ms() -> None:
    # Реальний наскрізний тест 10 паралельних POST /bookings через Nginx -> backend -> PostgreSQL.
    temp_email = f"race-{uuid.uuid4().hex[:10]}@test.local"
    payload = {
        "unit_id": 1,
        "check_in_date": "2028-05-10",
        "check_out_date": "2028-05-12",
        "extra_service_ids": [],
    }
    created_user_id: int | None = None

    async with httpx.AsyncClient(base_url=NGINX_BASE_URL, timeout=10.0) as client:
        health = await client.get("/api/v1/health")
        assert health.status_code == 200

        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": temp_email,
                "password": "Password123!",
                "full_name": "Тест Гонки",
            },
        )
        assert reg.status_code == 201, reg.text
        created_user_id = reg.json()["id"]

        try:
            start = time.perf_counter()
            responses = await asyncio.gather(
                *[client.post("/api/v1/bookings", json=payload) for _ in range(10)]
            )
            elapsed_ms = (time.perf_counter() - start) * 1000

            statuses = [r.status_code for r in responses]
            assert statuses.count(201) == 1, f"Очікували 1x201, отримали: {statuses}"
            assert statuses.count(409) == 9, f"Очікували 9x409, отримали: {statuses}"
            assert elapsed_ms <= 300.0, f"Перевищено ліміт 300 мс: {elapsed_ms:.1f} мс"

            for r in responses:
                if r.status_code == 409:
                    assert r.json()["code"] == "BOOKING_CONFLICT"

            winner = next(r.json() for r in responses if r.status_code == 201)

            owner_engine = create_async_engine(MAIN_OWNER_DB_URL, poolclass=NullPool)
            async with owner_engine.connect() as conn:
                booking_cnt = await conn.scalar(
                    text("SELECT COUNT(*) FROM bookings WHERE user_id = :uid"),
                    {"uid": created_user_id},
                )
                audit_cnt = await conn.scalar(
                    text(
                        "SELECT COUNT(*) FROM booking_audit_logs "
                        "WHERE booking_id = :bid AND new_status = 'hold'"
                    ),
                    {"bid": winner["id"]},
                )
                assert booking_cnt == 1
                assert audit_cnt == 1
            await owner_engine.dispose()
        finally:
            if created_user_id is not None:
                owner_engine = create_async_engine(MAIN_OWNER_DB_URL, poolclass=NullPool)
                async with owner_engine.begin() as conn:
                    await conn.execute(
                        text(
                            "DELETE FROM booking_audit_logs WHERE booking_id IN "
                            "(SELECT id FROM bookings WHERE user_id = :uid)"
                        ),
                        {"uid": created_user_id},
                    )
                    await conn.execute(
                        text("DELETE FROM bookings WHERE user_id = :uid"),
                        {"uid": created_user_id},
                    )
                    await conn.execute(
                        text("DELETE FROM users WHERE id = :uid"),
                        {"uid": created_user_id},
                    )
                await owner_engine.dispose()


@pytest.mark.asyncio
async def test_parallel_bookings_in_isolated_test_db(api_client: httpx.AsyncClient) -> None:
    await login_as(api_client, "client1@example.com", "Password123!")

    payload = {
        "unit_id": 2,
        "check_in_date": "2028-06-01",
        "check_out_date": "2028-06-04",
        "extra_service_ids": [],
    }

    responses = await asyncio.gather(
        *[api_client.post("/api/v1/bookings", json=payload) for _ in range(10)]
    )
    statuses = [r.status_code for r in responses]
    assert statuses.count(201) == 1
    assert statuses.count(409) == 9

    owner_engine = create_async_engine(TEST_OWNER_DB_URL, poolclass=NullPool)
    async with owner_engine.connect() as conn:
        bookings_count = await conn.scalar(text("SELECT COUNT(*) FROM bookings"))
        audit_count = await conn.scalar(text("SELECT COUNT(*) FROM booking_audit_logs"))
        assert bookings_count == 1
        assert audit_count == 1
    await owner_engine.dispose()
