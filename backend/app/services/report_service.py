from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models import Booking, PaymentTransaction, Unit
from app.schemas.manager import ManagerReportSummaryResponse


class ReportService:
    @staticmethod
    async def get_summary(
        session: AsyncSession,
        *,
        date_from: date | None,
        date_to: date | None,
    ) -> ManagerReportSummaryResponse:
        if date_from is not None and date_to is not None and date_to < date_from:
            raise AppException(
                status_code=422,
                code="INVALID_DATES",
                title="Некоректний період звіту",
                detail="Кінцева дата періоду не може бути меншою за початкову.",
            )

        booking_filters = []
        if date_from is not None:
            booking_filters.append(Booking.check_in_date >= date_from)
        if date_to is not None:
            booking_filters.append(Booking.check_in_date <= date_to)

        booking_stmt = select(
            func.count(Booking.id),
            func.count(Booking.id).filter(Booking.status == "hold"),
            func.count(Booking.id).filter(Booking.status == "confirmed"),
            func.count(Booking.id).filter(Booking.status == "cancelled"),
            func.count(Booking.id).filter(Booking.status == "expired"),
            func.coalesce(
                func.sum(Booking.total_amount).filter(Booking.status == "confirmed"),
                Decimal("0.00"),
            ),
        )
        if booking_filters:
            booking_stmt = booking_stmt.where(*booking_filters)

        b_row = (await session.execute(booking_stmt)).one()

        tx_stmt = select(
            func.count(PaymentTransaction.id).filter(PaymentTransaction.status == "completed"),
            func.coalesce(
                func.sum(PaymentTransaction.amount).filter(PaymentTransaction.status == "completed"),
                Decimal("0.00"),
            ),
            func.count(PaymentTransaction.id).filter(PaymentTransaction.status == "failed"),
            func.count(PaymentTransaction.id).filter(PaymentTransaction.status == "pending"),
        ).join(Booking, PaymentTransaction.booking_id == Booking.id)
        if booking_filters:
            tx_stmt = tx_stmt.where(*booking_filters)

        tx_row = (await session.execute(tx_stmt)).one()

        active_units_count = int(
            await session.scalar(select(func.count(Unit.id)).where(Unit.is_active.is_(True))) or 0
        )

        return ManagerReportSummaryResponse(
            date_from=date_from,
            date_to=date_to,
            total_bookings=int(b_row[0] or 0),
            hold_count=int(b_row[1] or 0),
            confirmed_count=int(b_row[2] or 0),
            cancelled_count=int(b_row[3] or 0),
            expired_count=int(b_row[4] or 0),
            total_confirmed_revenue=b_row[5],
            completed_payments_count=int(tx_row[0] or 0),
            completed_payments_amount=tx_row[1],
            failed_payments_count=int(tx_row[2] or 0),
            pending_payments_count=int(tx_row[3] or 0),
            active_units_count=active_units_count,
        )
