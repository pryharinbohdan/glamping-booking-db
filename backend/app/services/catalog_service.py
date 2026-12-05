from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.repositories.catalog_repo import CatalogRepository
from app.schemas.catalog import CategoryResponse, LocationResponse, UnitResponse
from app.schemas.common import PaginatedResponse, SortOrder


def build_stay_window(
    check_in_date: date | None,
    check_out_date: date | None,
) -> tuple[datetime, datetime, int] | None:
    if check_in_date is None and check_out_date is None:
        return None
    if check_in_date is None or check_out_date is None:
        raise AppException(
            status_code=422,
            code="VALIDATION_ERROR",
            title="Помилка валідації дат",
            detail="Потрібно вказати обидві дати: заїзду та виїзду.",
        )

    tz = ZoneInfo(get_settings().TZ)
    today_kyiv = datetime.now(tz).date()
    if check_in_date < today_kyiv:
        raise AppException(
            status_code=422,
            code="INVALID_DATES",
            title="Некоректні дати",
            detail="Дата заїзду не може бути в минулому.",
        )
    if check_out_date <= check_in_date:
        raise AppException(
            status_code=422,
            code="INVALID_DATES",
            title="Некоректні дати",
            detail="Дата виїзду має бути пізнішою за дату заїзду.",
        )

    # Єдине правило доби бронювання: [14:00, 12:00) у часовому поясі Europe/Kyiv.
    check_in_dt = datetime.combine(check_in_date, time(14, 0), tzinfo=tz)
    check_out_dt = datetime.combine(check_out_date, time(12, 0), tzinfo=tz)
    nights = (check_out_date - check_in_date).days
    return check_in_dt, check_out_dt, nights


class CatalogService:
    @staticmethod
    async def list_public_locations(
        session: AsyncSession,
        *,
        search: str | None,
        region: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[LocationResponse]:
        items, total = await CatalogRepository.list_locations(
            session,
            include_inactive=False,
            search=search,
            region=region,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[LocationResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def list_public_categories(
        session: AsyncSession,
        *,
        min_capacity: int | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[CategoryResponse]:
        items, total = await CatalogRepository.list_categories(
            session,
            include_inactive=False,
            min_capacity=min_capacity,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[CategoryResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def list_public_units(
        session: AsyncSession,
        *,
        location_id: int | None,
        category_id: int | None,
        guests: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        search: str | None,
        check_in_date: date | None,
        check_out_date: date | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[UnitResponse]:
        stay_window = build_stay_window(check_in_date, check_out_date)
        check_in_dt = stay_window[0] if stay_window else None
        check_out_dt = stay_window[1] if stay_window else None
        nights = stay_window[2] if stay_window else None

        items, total = await CatalogRepository.list_units(
            session,
            include_inactive=False,
            location_id=location_id,
            category_id=category_id,
            guests=guests,
            min_price=min_price,
            max_price=max_price,
            search=search,
            check_in_dt=check_in_dt,
            check_out_dt=check_out_dt,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )

        dto_items = [
            UnitResponse.from_unit(
                unit,
                check_in_date=check_in_date if nights else None,
                check_out_date=check_out_date if nights else None,
                nights=nights,
                estimated_total=(unit.category.base_price_per_night * nights) if nights else None,
                is_available=True if nights else None,
            )
            for unit in items
        ]
        return PaginatedResponse.create(
            items=dto_items,
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def get_public_unit(
        session: AsyncSession,
        unit_id: int,
        *,
        check_in_date: date | None,
        check_out_date: date | None,
    ) -> UnitResponse:
        stay_window = build_stay_window(check_in_date, check_out_date)
        unit = await CatalogRepository.get_unit_by_id(session, unit_id, only_active=True)
        if unit is None:
            raise AppException(
                status_code=404,
                code="UNIT_NOT_FOUND",
                title="Будиночок не знайдено",
                detail="Юніт не існує або тимчасово недоступний для бронювання.",
            )

        if stay_window is None:
            return UnitResponse.from_unit(unit)

        check_in_dt, check_out_dt, nights = stay_window
        available = await CatalogRepository.is_unit_available(
            session, unit.id, check_in_dt, check_out_dt
        )
        return UnitResponse.from_unit(
            unit,
            check_in_date=check_in_date,
            check_out_date=check_out_date,
            nights=nights,
            estimated_total=unit.category.base_price_per_night * nights,
            is_available=available,
        )
