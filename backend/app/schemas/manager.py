from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models import Booking, BookingAuditLog
from app.schemas.booking import BookingResponse


class BookingUserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    phone: str | None


class ManagerBookingResponse(BookingResponse):
    user: BookingUserSummary

    @classmethod
    def from_manager_booking(cls, booking: Booking, *, now_utc: datetime) -> "ManagerBookingResponse":
        base = BookingResponse.from_booking(booking, now_utc=now_utc)
        return cls(
            **base.model_dump(),
            user=BookingUserSummary.model_validate(booking.user),
        )


class BookingAuditLogResponse(BaseModel):
    id: int
    booking_id: int
    changed_by_user_id: int | None
    changed_by_email: str | None
    old_status: str | None
    new_status: str
    reason: str | None
    created_at: datetime

    @classmethod
    def from_log(cls, entry: BookingAuditLog) -> "BookingAuditLogResponse":
        return cls(
            id=entry.id,
            booking_id=entry.booking_id,
            changed_by_user_id=entry.changed_by_user_id,
            changed_by_email=entry.changed_by_user.email if entry.changed_by_user else None,
            old_status=entry.old_status,
            new_status=entry.new_status,
            reason=entry.reason,
            created_at=entry.created_at,
        )


class ManagerReportSummaryResponse(BaseModel):
    date_from: date | None
    date_to: date | None
    total_bookings: int
    hold_count: int
    confirmed_count: int
    cancelled_count: int
    expired_count: int
    total_confirmed_revenue: Decimal
    completed_payments_count: int
    completed_payments_amount: Decimal
    failed_payments_count: int
    pending_payments_count: int
    active_units_count: int
