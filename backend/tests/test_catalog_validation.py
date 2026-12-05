import httpx
import pytest

from tests.conftest import login_as


@pytest.mark.asyncio
async def test_pagination_stable_sort_and_tstzrange_availability(
    api_client: httpx.AsyncClient,
) -> None:
    page1 = await api_client.get("/api/v1/units?page=1&page_size=2&sort_by=price&sort_order=asc")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 6
    assert body1["total_pages"] == 3
    assert [u["id"] for u in body1["items"]] == [1, 4]

    # Бронюємо юніт 1 на 2028-11-10 .. 2028-11-12 [14:00, 12:00)
    await login_as(api_client, "client1@example.com", "Password123!")
    book_res = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-11-10",
            "check_out_date": "2028-11-12",
            "extra_service_ids": [],
        },
    )
    assert book_res.status_code == 201

    # Пошук на пересічні дати не показує юніт 1
    overlap = await api_client.get(
        "/api/v1/units?check_in_date=2028-11-11&check_out_date=2028-11-13&page_size=20"
    )
    assert overlap.status_code == 200
    assert 1 not in [u["id"] for u in overlap.json()["items"]]

    # Виїзд о 12:00 і новий заїзд о 14:00 того ж дня (2028-11-12) не конфліктують!
    same_day_turnover = await api_client.get(
        "/api/v1/units/1?check_in_date=2028-11-12&check_out_date=2028-11-14"
    )
    assert same_day_turnover.status_code == 200
    detail = same_day_turnover.json()
    assert detail["is_available"] is True
    assert detail["nights"] == 2
    assert detail["estimated_total"] == "3600.00"


@pytest.mark.asyncio
async def test_sort_by_sql_injection_and_rfc9457_validation(
    api_client: httpx.AsyncClient,
) -> None:
    sqli = await api_client.get("/api/v1/units?sort_by=id;DROP%20TABLE%20units;--")
    assert sqli.status_code == 422
    assert sqli.headers["content-type"].startswith("application/problem+json")
    assert sqli.json()["code"] == "VALIDATION_ERROR"

    # Непорожній extra_service_ids відхиляється з RFC 9457 422
    await login_as(api_client, "client1@example.com", "Password123!")
    bad_extra = await api_client.post(
        "/api/v1/bookings",
        json={
            "unit_id": 1,
            "check_in_date": "2028-12-01",
            "check_out_date": "2028-12-03",
            "extra_service_ids": [1],
        },
    )
    assert bad_extra.status_code == 422
    assert bad_extra.headers["content-type"].startswith("application/problem+json")
    assert bad_extra.json()["code"] == "VALIDATION_ERROR"
