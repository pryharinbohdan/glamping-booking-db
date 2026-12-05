import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import TEST_OWNER_DB_URL, login_as


@pytest.mark.asyncio
async def test_webhook_at_15_01_rejects_expired_hold(api_client: httpx.AsyncClient) -> None:
    await login_as(api_client, "client1@example.com", "Password123!")

    create_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-07-01",
            "check_out_date": "2028-07-03",
            "extra_service_ids": [],
        },
    )
    assert create_res.status_code == 201
    booking = create_res.json()
    assert 850 <= booking["remaining_seconds"] <= 900

    pay_res = await api_client.post(f"/api/v1/bookings/{booking['id']}/payments")
    assert pay_res.status_code == 201
    tx_ref = pay_res.json()["transaction_ref"]

    # Зсуваємо expires_at у минуле (імітуємо 15:01).
    owner_engine = create_async_engine(TEST_OWNER_DB_URL, poolclass=NullPool)
    async with owner_engine.begin() as conn:
        await conn.execute(
            text("UPDATE bookings SET expires_at = now() - interval '1 minute' WHERE id = :bid"),
            {"bid": booking["id"]},
        )

    webhook_res = await api_client.post(
        "/api/v1/payments/mock-webhook",
        json={"transaction_ref": tx_ref, "outcome": "success"},
    )
    assert webhook_res.status_code == 409
    assert webhook_res.json()["code"] == "HOLD_EXPIRED"

    async with owner_engine.connect() as conn:
        b_status = await conn.scalar(
            text("SELECT status FROM bookings WHERE id = :bid"),
            {"bid": booking["id"]},
        )
        tx_status = await conn.scalar(
            text("SELECT status FROM payment_transactions WHERE transaction_ref = :ref"),
            {"ref": tx_ref},
        )
        expired_audits = await conn.scalar(
            text(
                "SELECT COUNT(*) FROM booking_audit_logs "
                "WHERE booking_id = :bid AND old_status = 'hold' AND new_status = 'expired'"
            ),
            {"bid": booking["id"]},
        )
        assert b_status == "expired"
        assert tx_status == "failed"
        assert expired_audits == 1
    await owner_engine.dispose()


@pytest.mark.asyncio
async def test_two_step_payment_fail_then_success_and_lazy_expire(
    api_client: httpx.AsyncClient,
) -> None:
    await login_as(api_client, "client1@example.com", "Password123!")

    res_b1 = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-08-01",
            "check_out_date": "2028-08-03",
            "extra_service_ids": [],
        },
    )
    assert res_b1.status_code == 201
    b1_id = res_b1.json()["id"]

    # Ідемпотентний pending
    p1 = await api_client.post(f"/api/v1/bookings/{b1_id}/payments")
    p2 = await api_client.post(f"/api/v1/bookings/{b1_id}/payments")
    assert p1.status_code == 201 and p2.status_code == 201
    assert p1.json()["transaction_ref"] == p2.json()["transaction_ref"]

    # Відмова банку лишає бронь у hold
    fail_wh = await api_client.post(
        "/api/v1/payments/mock-webhook",
        json={
            "transaction_ref": p1.json()["transaction_ref"],
            "outcome": "fail",
            "failure_reason": "Недостатньо коштів",
        },
    )
    assert fail_wh.status_code == 200
    assert fail_wh.json()["transaction"]["status"] == "failed"
    assert fail_wh.json()["booking_status"] == "hold"

    # Повторна спроба -> success -> confirmed
    p3 = await api_client.post(f"/api/v1/bookings/{b1_id}/payments")
    assert p3.status_code == 201
    assert p3.json()["transaction_ref"] != p1.json()["transaction_ref"]

    ok_wh = await api_client.post(
        "/api/v1/payments/mock-webhook",
        json={"transaction_ref": p3.json()["transaction_ref"], "outcome": "success"},
    )
    assert ok_wh.status_code == 200
    assert ok_wh.json()["transaction"]["status"] == "completed"
    assert ok_wh.json()["booking_status"] == "confirmed"

    # Ліниве переведення простроченого hold у expired при бронюванні іншим клієнтом
    stale_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 2,
            "check_in_date": "2028-08-10",
            "check_out_date": "2028-08-12",
            "extra_service_ids": [],
        },
    )
    assert stale_res.status_code == 201
    stale_id = stale_res.json()["id"]

    owner_engine = create_async_engine(TEST_OWNER_DB_URL, poolclass=NullPool)
    async with owner_engine.begin() as conn:
        await conn.execute(
            text("UPDATE bookings SET expires_at = now() - interval '2 minutes' WHERE id = :bid"),
            {"bid": stale_id},
        )

    await login_as(api_client, "client2@example.com", "Password123!")
    new_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 2,
            "check_in_date": "2028-08-10",
            "check_out_date": "2028-08-12",
            "extra_service_ids": [],
        },
    )
    assert new_res.status_code == 201

    async with owner_engine.connect() as conn:
        stale_status = await conn.scalar(
            text("SELECT status FROM bookings WHERE id = :bid"),
            {"bid": stale_id},
        )
        sys_actor = await conn.scalar(
            text(
                "SELECT changed_by_user_id FROM booking_audit_logs "
                "WHERE booking_id = :bid AND new_status = 'expired'"
            ),
            {"bid": stale_id},
        )
        assert stale_status == "expired"
        assert sys_actor is None
    await owner_engine.dispose()
