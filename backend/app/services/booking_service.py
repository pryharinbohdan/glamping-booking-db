from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models import Booking, User
from app.repositories.booking_repo import BookingRepository
from app.repositories.catalog_repo import CatalogRepository
from app.schemas.booking import BookingCancelRequest, BookingCreateRequest, BookingResponse
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.manager import BookingAuditLogResponse, ManagerBookingResponse
from app.services.catalog_service import build_stay_window

HOLD_TTL_MINUTES = 15


def _is_gist_conflict(exc: IntegrityError) -> bool:
    orig = exc.orig
    sqlstate = getattr(orig, "sqlstate", None) or getattr(getattr(orig, "__cause__", None), "sqlstate", None)
    return sqlstate == "23P01" or "ex_bookings_no_overlap" in str(orig)


class BookingService:
    @staticmethod
    async def create_hold(
        session: AsyncSession,
        *,
        current_user: User,
        payload: BookingCreateRequest,
    ) -> BookingResponse:
        stay_window = build_stay_window(payload.check_in_date, payload.check_out_date)
        assert stay_window is not None
        check_in_dt, check_out_dt, nights = stay_window

        unit = await CatalogRepository.get_unit_by_id(session, payload.unit_id, only_active=True)
        if unit is None:
            raise AppException(
                status_code=404,
                code="UNIT_NOT_FOUND",
                title="Будиночок не знайдено",
                detail="Юніт не існує або деактивований і недоступний для бронювання.",
            )

        # Одна транзакція БД: закриваємо прострочені hold -> вставляємо новий hold -> фіксуємо аудит.
        expired_ids = await BookingRepository.expire_overlapping_holds(
            session,
            unit_id=unit.id,
            check_in_dt=check_in_dt,
            check_out_dt=check_out_dt,
        )
        for expired_id in expired_ids:
            await BookingRepository.add_audit_log(
                session,
                booking_id=expired_id,
                changed_by_user_id=None,
                old_status="hold",
                new_status="expired",
                reason="Автоматичне закриття простроченого hold перед новим бронюванням",
            )

        now_db = await BookingRepository.get_db_now(session)
        expires_at = now_db + timedelta(minutes=HOLD_TTL_MINUTES)
        total_amount = unit.category.base_price_per_night * nights

        booking = Booking(
            unit_id=unit.id,
            user_id=current_user.id,
            check_in_date=payload.check_in_date,
            check_out_date=payload.check_out_date,
            stay_period=func.tstzrange(check_in_dt, check_out_dt, "[)"),
            status="hold",
            expires_at=expires_at,
            total_amount=total_amount,
        )
        session.add(booking)

        try:
            await session.flush()
        except IntegrityError as exc:
            await session.rollback()
            if _is_gist_conflict(exc):
                raise AppException(
                    status_code=409,
                    code="BOOKING_CONFLICT",
                    title="Дати вже зайняті",
                    detail="Обраний будиночок уже заброньований або утримується іншим клієнтом на ці дати.",
                ) from exc
            raise

        await BookingRepository.add_audit_log(
            session,
            booking_id=booking.id,
            changed_by_user_id=current_user.id,
            old_status=None,
            new_status="hold",
            reason="Створено тимчасове утримання (hold на 15 хв)",
        )
        await session.commit()

        loaded = await BookingRepository.get_by_id_with_details(session, booking.id)
        if loaded is None:
            raise AppException(
                status_code=500,
                code="BOOKING_LOAD_FAILED",
                title="Помилка завантаження бронювання",
                detail="Не вдалося завантажити створене бронювання.",
            )
        now_after = await BookingRepository.get_db_now(session)
        return BookingResponse.from_booking(loaded, now_utc=now_after)

    @staticmethod
    async def list_my_bookings(
        session: AsyncSession,
        *,
        current_user: User,
        status: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[BookingResponse]:
        items, total = await BookingRepository.list_bookings(
            session,
            user_id=current_user.id,
            unit_id=None,
            status=status,
            date_from=None,
            date_to=None,
            with_user=False,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        now_db = await BookingRepository.get_db_now(session)
        return PaginatedResponse.create(
            items=[BookingResponse.from_booking(item, now_utc=now_db) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def get_booking_detail(
        session: AsyncSession,
        *,
        booking_id: int,
        current_user: User,
    ) -> BookingResponse:
        booking = await BookingRepository.get_by_id_with_details(session, booking_id)
        if booking is None:
            raise AppException(
                status_code=404,
                code="BOOKING_NOT_FOUND",
                title="Бронювання не знайдено",
                detail=f"Бронювання з id={booking_id} не знайдено.",
            )
        if current_user.role.name != "manager" and booking.user_id != current_user.id:
            raise AppException(
                status_code=403,
                code="FORBIDDEN",
                title="Доступ заборонено",
                detail="Ви можете переглядати лише власні бронювання.",
            )
        now_db = await BookingRepository.get_db_now(session)
        return BookingResponse.from_booking(booking, now_utc=now_db)

    @staticmethod
    async def cancel_booking(
        session: AsyncSession,
        *,
        booking_id: int,
        actor: User,
        payload: BookingCancelRequest | None,
        as_manager: bool = False,
    ) -> BookingResponse:
        booking = await BookingRepository.get_by_id_for_update(session, booking_id)
        if booking is None:
            raise AppException(
                status_code=404,
                code="BOOKING_NOT_FOUND",
                title="Бронювання не знайдено",
                detail=f"Бронювання з id={booking_id} не знайдено.",
            )

        if not as_manager and booking.user_id != actor.id:
            raise AppException(
                status_code=403,
                code="FORBIDDEN",
                title="Доступ заборонено",
                detail="Ви не можете скасувати чуже бронювання.",
            )

        if booking.status == "cancelled":
            raise AppException(
                status_code=409,
                code="ALREADY_CANCELLED",
                title="Бронювання вже скасовано",
                detail="Це бронювання вже має статус скасованого.",
            )
        if booking.status == "expired":
            raise AppException(
                status_code=409,
                code="BOOKING_EXPIRED",
                title="Термін утримання минув",
                detail="Бронювання вже перейшло у статус простроченого.",
            )

        now_db = await BookingRepository.get_db_now(session)
        if booking.status == "hold" and (booking.expires_at is None or booking.expires_at <= now_db):
            booking.status = "expired"
            await BookingRepository.add_audit_log(
                session,
                booking_id=booking.id,
                changed_by_user_id=actor.id,
                old_status="hold",
                new_status="expired",
                reason="Виявлено прострочений hold під час спроби скасування",
            )
            await session.commit()
            raise AppException(
                status_code=409,
                code="HOLD_EXPIRED",
                title="Час утримання вичерпано",
                detail="15-хвилинне утримання (hold) уже завершилося.",
            )

        tz = ZoneInfo(get_settings().TZ)
        check_in_at = datetime.combine(booking.check_in_date, time(14, 0), tzinfo=tz)
        if now_db >= check_in_at:
            raise AppException(
                status_code=409,
                code="CANCELLATION_WINDOW_CLOSED",
                title="Скасування неможливе",
                detail="Скасувати бронювання можна лише до часу заїзду (14:00 у день заїзду).",
            )

        old_status = booking.status
        booking.status = "cancelled"
        booking.expires_at = None
        default_reason = "Скасовано менеджером" if as_manager else "Скасовано клієнтом"
        await BookingRepository.add_audit_log(
            session,
            booking_id=booking.id,
            changed_by_user_id=actor.id,
            old_status=old_status,
            new_status="cancelled",
            reason=(payload.reason if payload and payload.reason else default_reason),
        )
        await session.commit()

        loaded = await BookingRepository.get_by_id_with_details(
            session, booking.id, with_user=as_manager
        )
        assert loaded is not None
        now_after = await BookingRepository.get_db_now(session)
        if as_manager:
            return ManagerBookingResponse.from_manager_booking(loaded, now_utc=now_after)
        return BookingResponse.from_booking(loaded, now_utc=now_after)

    @staticmethod
    async def list_manager_bookings(
        session: AsyncSession,
        *,
        status: str | None,
        unit_id: int | None,
        user_id: int | None,
        date_from: date | None,
        date_to: date | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[ManagerBookingResponse]:
        items, total = await BookingRepository.list_bookings(
            session,
            user_id=user_id,
            unit_id=unit_id,
            status=status,
            date_from=date_from,
            date_to=date_to,
            with_user=True,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        now_db = await BookingRepository.get_db_now(session)
        return PaginatedResponse.create(
            items=[ManagerBookingResponse.from_manager_booking(item, now_utc=now_db) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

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
    ) -> PaginatedResponse[BookingAuditLogResponse]:
        items, total = await BookingRepository.list_audit_logs(
            session,
            booking_id=booking_id,
            new_status=new_status,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[BookingAuditLogResponse.from_log(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )
