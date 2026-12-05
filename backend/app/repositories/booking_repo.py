from datetime import date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Booking, BookingAuditLog, Unit
from app.schemas.common import SortOrder, resolve_sort_column

BOOKING_SORT_MAP = {
    "id": Booking.id,
    "created_at": Booking.created_at,
    "check_in_date": Booking.check_in_date,
    "check_out_date": Booking.check_out_date,
    "total_amount": Booking.total_amount,
    "status": Booking.status,
}

AUDIT_SORT_MAP = {
    "id": BookingAuditLog.id,
    "created_at": BookingAuditLog.created_at,
    "new_status": BookingAuditLog.new_status,
}


def _apply_sort(stmt, sort_column, sort_order: SortOrder, fallback_column):
    primary = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    if sort_column is fallback_column:
        return stmt.order_by(primary)
    return stmt.order_by(primary, fallback_column.asc())


class BookingRepository:
    @staticmethod
    async def get_db_now(session: AsyncSession) -> datetime:
        now_val = await session.scalar(select(func.now()))
        return now_val

    @staticmethod
    async def expire_overlapping_holds(
        session: AsyncSession,
        *,
        unit_id: int,
        check_in_dt: datetime,
        check_out_dt: datetime,
    ) -> list[int]:
        # Атомарний UPDATE ... RETURNING переводить прострочені hold в expired,
        # не допускаючи дублів записів аудиту при паралельних запитах.
        requested_range = func.tstzrange(check_in_dt, check_out_dt, "[)")
        stmt = (
            update(Booking)
            .where(
                Booking.unit_id == unit_id,
                Booking.status == "hold",
                Booking.expires_at.is_not(None),
                Booking.expires_at <= func.now(),
                Booking.stay_period.op("&&")(requested_range),
            )
            .values(status="expired")
            .returning(Booking.id)
        )
        result = await session.scalars(stmt)
        return list(result.all())

    @staticmethod
    async def add_audit_log(
        session: AsyncSession,
        *,
        booking_id: int,
        changed_by_user_id: int | None,
        old_status: str | None,
        new_status: str,
        reason: str | None,
    ) -> BookingAuditLog:
        entry = BookingAuditLog(
            booking_id=booking_id,
            changed_by_user_id=changed_by_user_id,
            old_status=old_status,
            new_status=new_status,
            reason=reason,
        )
        session.add(entry)
        return entry

    @staticmethod
    async def get_by_id_with_details(
        session: AsyncSession,
        booking_id: int,
        *,
        with_user: bool = False,
    ) -> Booking | None:
        options = [
            selectinload(Booking.unit).selectinload(Unit.location),
            selectinload(Booking.unit).selectinload(Unit.category),
        ]
        if with_user:
            options.append(selectinload(Booking.user))
        stmt = select(Booking).options(*options).where(Booking.id == booking_id)
        return await session.scalar(stmt)

    @staticmethod
    async def get_by_id_for_update(session: AsyncSession, booking_id: int) -> Booking | None:
        stmt = select(Booking).where(Booking.id == booking_id).with_for_update()
        return await session.scalar(stmt)

    @staticmethod
    async def list_bookings(
        session: AsyncSession,
        *,
        user_id: int | None,
        unit_id: int | None,
        status: str | None,
        date_from: date | None,
        date_to: date | None,
        with_user: bool,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> tuple[list[Booking], int]:
        sort_col = resolve_sort_column(sort_by, BOOKING_SORT_MAP)

        options = [
            selectinload(Booking.unit).selectinload(Unit.location),
            selectinload(Booking.unit).selectinload(Unit.category),
        ]
        if with_user:
            options.append(selectinload(Booking.user))

        stmt = select(Booking).options(*options)
        count_stmt = select(func.count(Booking.id))

        filters = []
        if user_id is not None:
            filters.append(Booking.user_id == user_id)
        if unit_id is not None:
            filters.append(Booking.unit_id == unit_id)
        if status is not None:
            filters.append(Booking.status == status)
        if date_from is not None:
            filters.append(Booking.check_in_date >= date_from)
        if date_to is not None:
            filters.append(Booking.check_in_date <= date_to)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await session.scalar(count_stmt) or 0)
        stmt = _apply_sort(stmt, sort_col, sort_order, Booking.id)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = list((await session.scalars(stmt)).all())
        return items, total

    @staticmethod
    async def list_audit_logs(
        session: AsyncSession,
        *,
        booking_id: int | None,
        new_status: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> tuple[list[BookingAuditLog], int]:
        sort_col = resolve_sort_column(sort_by, AUDIT_SORT_MAP)

        stmt = select(BookingAuditLog).options(selectinload(BookingAuditLog.changed_by_user))
        count_stmt = select(func.count(BookingAuditLog.id))

        filters = []
        if booking_id is not None:
            filters.append(BookingAuditLog.booking_id == booking_id)
        if new_status is not None:
            filters.append(BookingAuditLog.new_status == new_status)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await session.scalar(count_stmt) or 0)
        stmt = _apply_sort(stmt, sort_col, sort_order, BookingAuditLog.id)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        items = list((await session.scalars(stmt)).all())
        return items, total
