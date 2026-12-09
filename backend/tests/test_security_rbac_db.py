import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import TEST_APP_DB_URL, TEST_OWNER_DB_URL, login_as


@pytest.mark.asyncio
async def test_rbac_and_idor_protection(api_client: httpx.AsyncClient) -> None:
    # Гість не має доступу до приватних і менеджерських маршрутів
    assert (await api_client.get("/api/v1/bookings/my")).status_code == 401
    assert (await api_client.get("/api/v1/manager/units")).status_code == 401

    # Клієнт 1 створює бронь
    await login_as(api_client, "client1@example.com", "Password123!")
    b_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-09-01",
            "check_out_date": "2028-09-03",
            "extra_service_ids": [],
        },
    )
    assert b_res.status_code == 201
    b_id = b_res.json()["id"]

    # Клієнт 1 не має доступу до менеджерських маршрутів
    assert (await api_client.get("/api/v1/manager/units")).status_code == 403
    assert (await api_client.get("/api/v1/manager/audit-logs")).status_code == 403
    assert (await api_client.get("/api/v1/manager/reports/summary")).status_code == 403

    # Клієнт 2 не може читати/скасовувати/оплачувати чужу бронь (IDOR)
    await login_as(api_client, "client2@example.com", "Password123!")
    assert (await api_client.get(f"/api/v1/bookings/{b_id}")).status_code == 403
    assert (await api_client.post(f"/api/v1/bookings/{b_id}/cancel")).status_code == 403
    assert (await api_client.post(f"/api/v1/bookings/{b_id}/payments")).status_code == 403


@pytest.mark.asyncio
async def test_glamping_app_cannot_delete_or_update_audit_logs(
    api_client: httpx.AsyncClient,
) -> None:
    await login_as(api_client, "client1@example.com", "Password123!")
    b_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-09-10",
            "check_out_date": "2028-09-12",
            "extra_service_ids": [],
        },
    )
    assert b_res.status_code == 201

    app_engine = create_async_engine(TEST_APP_DB_URL, poolclass=NullPool)
    async with app_engine.begin() as conn:
        with pytest.raises((ProgrammingError, DBAPIError)) as del_exc:
            await conn.execute(text("DELETE FROM booking_audit_logs"))
        assert "permission denied" in str(del_exc.value).lower()

    async with app_engine.begin() as conn:
        with pytest.raises((ProgrammingError, DBAPIError)) as upd_exc:
            await conn.execute(text("UPDATE booking_audit_logs SET reason = 'tamper'"))
        assert "permission denied" in str(upd_exc.value).lower()
    await app_engine.dispose()


@pytest.mark.asyncio
async def test_hybrid_delete_d012_for_units(api_client: httpx.AsyncClient) -> None:
    await login_as(api_client, "manager@glamping.local", "Manager123!")

    # Юніт без бронювань -> фізичне видалення ("deleted")
    created = await api_client.post(
        "/api/v1/manager/units",
        json={
            "location_id": 1,
            "category_id": 1,
            "name": "Тимчасовий тент",
            "description": "Для тесту D-012",
            "image_path": "/media/units/unit-1.webp",
            "is_active": True,
        },
    )
    assert created.status_code == 201
    temp_unit_id = created.json()["id"]

    del_clean = await api_client.delete(f"/api/v1/manager/units/{temp_unit_id}")
    assert del_clean.status_code == 200
    assert del_clean.json()["action"] == "deleted"

    # Юніт із бронюванням -> деактивація ("deactivated") і зникнення з публічного каталогу
    await login_as(api_client, "client1@example.com", "Password123!")
    hold_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-10-01",
            "check_out_date": "2028-10-02",
            "extra_service_ids": [],
        },
    )
    assert hold_res.status_code == 201

    await login_as(api_client, "manager@glamping.local", "Manager123!")
    del_used = await api_client.delete("/api/v1/manager/units/1")
    assert del_used.status_code == 200
    assert del_used.json()["action"] == "deactivated"

    owner_engine = create_async_engine(TEST_OWNER_DB_URL, poolclass=NullPool)
    async with owner_engine.connect() as conn:
        is_active = await conn.scalar(text("SELECT is_active FROM units WHERE id = 1"))
        assert is_active is False
    await owner_engine.dispose()

    pub_res = await api_client.get("/api/v1/units/1")
    assert pub_res.status_code == 404
