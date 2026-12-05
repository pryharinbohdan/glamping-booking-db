from datetime import datetime
from decimal import Decimal

from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Booking, Category, Location, Unit
from app.schemas.common import SortOrder, resolve_sort_column

LOCATION_SORT_MAP = {
    "id": Location.id,
    "name": Location.name,
    "region": Location.region,
    "created_at": Location.created_at,
}

CATEGORY_SORT_MAP = {
    "id": Category.id,
    "name": Category.name,
    "base_price_per_night": Category.base_price_per_night,
    "capacity": Category.capacity,
    "created_at": Category.created_at,
}

UNIT_SORT_MAP = {
    "id": Unit.id,
    "name": Unit.name,
    "price": Category.base_price_per_night,
    "capacity": Category.capacity,
    "created_at": Unit.created_at,
}


def _apply_sort(stmt, sort_column, sort_order: SortOrder, fallback_column):
    primary = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    if sort_column is fallback_column:
        return stmt.order_by(primary)
    return stmt.order_by(primary, fallback_column.asc())


class CatalogRepository:
    # ---------- LOCATIONS ----------
    @staticmethod
    async def list_locations(
        session: AsyncSession,
        *,
        include_inactive: bool,
        search: str | None,
        region: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> tuple[list[Location], int]:
        sort_col = resolve_sort_column(sort_by, LOCATION_SORT_MAP)
        stmt = select(Location)
        count_stmt = select(func.count(Location.id))

        filters = []
        if not include_inactive:
            filters.append(Location.is_active.is_(True))
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Location.name.ilike(pattern), Location.region.ilike(pattern)))
        if region:
            filters.append(Location.region.ilike(f"%{region.strip()}%"))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await session.scalar(count_stmt) or 0)
        stmt = _apply_sort(stmt, sort_col, sort_order, Location.id)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = list((await session.scalars(stmt)).all())
        return items, total

    @staticmethod
    async def get_location_by_id(session: AsyncSession, location_id: int) -> Location | None:
        return await session.scalar(select(Location).where(Location.id == location_id))

    @staticmethod
    async def location_has_units(session: AsyncSession, location_id: int) -> bool:
        stmt = select(exists().where(Unit.location_id == location_id))
        return bool(await session.scalar(stmt))

    # ---------- CATEGORIES ----------
    @staticmethod
    async def list_categories(
        session: AsyncSession,
        *,
        include_inactive: bool,
        min_capacity: int | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> tuple[list[Category], int]:
        sort_col = resolve_sort_column(sort_by, CATEGORY_SORT_MAP)
        stmt = select(Category)
        count_stmt = select(func.count(Category.id))

        filters = []
        if not include_inactive:
            filters.append(Category.is_active.is_(True))
        if min_capacity is not None:
            filters.append(Category.capacity >= min_capacity)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await session.scalar(count_stmt) or 0)
        stmt = _apply_sort(stmt, sort_col, sort_order, Category.id)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = list((await session.scalars(stmt)).all())
        return items, total

    @staticmethod
    async def get_category_by_id(session: AsyncSession, category_id: int) -> Category | None:
        return await session.scalar(select(Category).where(Category.id == category_id))

    @staticmethod
    async def category_has_units(session: AsyncSession, category_id: int) -> bool:
        stmt = select(exists().where(Unit.category_id == category_id))
        return bool(await session.scalar(stmt))

    # ---------- UNITS ----------
    @staticmethod
    def _active_booking_overlap_exists(check_in_dt: datetime, check_out_dt: datetime):
        requested_range = func.tstzrange(check_in_dt, check_out_dt, "[)")
        # Відсіюємо лише підтверджені броні або активні hold (expires_at > now()); прострочені hold уже не блокують.
        return exists().where(
            Booking.unit_id == Unit.id,
            Booking.stay_period.op("&&")(requested_range),
            or_(
                Booking.status == "confirmed",
                (Booking.status == "hold") & (Booking.expires_at > func.now()),
            ),
        )

    @staticmethod
    async def list_units(
        session: AsyncSession,
        *,
        include_inactive: bool,
        location_id: int | None,
        category_id: int | None,
        guests: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        search: str | None,
        check_in_dt: datetime | None,
        check_out_dt: datetime | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> tuple[list[Unit], int]:
        sort_col = resolve_sort_column(sort_by, UNIT_SORT_MAP)

        stmt = (
            select(Unit)
            .join(Unit.location)
            .join(Unit.category)
            .options(selectinload(Unit.location), selectinload(Unit.category))
        )
        count_stmt = select(func.count(Unit.id)).join(Unit.location).join(Unit.category)

        filters = []
        if not include_inactive:
            filters.extend(
                [
                    Unit.is_active.is_(True),
                    Location.is_active.is_(True),
                    Category.is_active.is_(True),
                ]
            )
        if location_id is not None:
            filters.append(Unit.location_id == location_id)
        if category_id is not None:
            filters.append(Unit.category_id == category_id)
        if guests is not None:
            filters.append(Category.capacity >= guests)
        if min_price is not None:
            filters.append(Category.base_price_per_night >= min_price)
        if max_price is not None:
            filters.append(Category.base_price_per_night <= max_price)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Unit.name.ilike(pattern),
                    Location.name.ilike(pattern),
                    Location.region.ilike(pattern),
                    Category.name.ilike(pattern),
                )
            )
        if check_in_dt is not None and check_out_dt is not None:
            filters.append(~CatalogRepository._active_booking_overlap_exists(check_in_dt, check_out_dt))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await session.scalar(count_stmt) or 0)
        stmt = _apply_sort(stmt, sort_col, sort_order, Unit.id)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = list((await session.scalars(stmt)).all())
        return items, total

    @staticmethod
    async def get_unit_by_id(
        session: AsyncSession,
        unit_id: int,
        *,
        only_active: bool = False,
    ) -> Unit | None:
        stmt = (
            select(Unit)
            .join(Unit.location)
            .join(Unit.category)
            .options(selectinload(Unit.location), selectinload(Unit.category))
            .where(Unit.id == unit_id)
        )
        if only_active:
            stmt = stmt.where(
                Unit.is_active.is_(True),
                Location.is_active.is_(True),
                Category.is_active.is_(True),
            )
        return await session.scalar(stmt)

    @staticmethod
    async def is_unit_available(
        session: AsyncSession,
        unit_id: int,
        check_in_dt: datetime,
        check_out_dt: datetime,
    ) -> bool:
        requested_range = func.tstzrange(check_in_dt, check_out_dt, "[)")
        conflict_stmt = select(
            exists().where(
                Booking.unit_id == unit_id,
                Booking.stay_period.op("&&")(requested_range),
                or_(
                    Booking.status == "confirmed",
                    (Booking.status == "hold") & (Booking.expires_at > func.now()),
                ),
            )
        )
        return not bool(await session.scalar(conflict_stmt))

    @staticmethod
    async def unit_has_bookings(session: AsyncSession, unit_id: int) -> bool:
        stmt = select(exists().where(Booking.unit_id == unit_id))
        return bool(await session.scalar(stmt))
