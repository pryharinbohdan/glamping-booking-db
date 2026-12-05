from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import Booking
from app.schemas.catalog import UnitResponse

BookingStatus = Literal["hold", "confirmed", "expired", "cancelled"]


class BookingCreateRequest(BaseModel):
    unit_id: int = Field(ge=1)
    check_in_date: date
    check_out_date: date
    # Заділ під майбутній функціонал додаткових послуг (у ядрі приймається лише порожній список).
    extra_service_ids: list[int] = Field(default_factory=list)

    @field_validator("extra_service_ids")
    @classmethod
    def ensure_empty_extra_services(cls, value: list[int]) -> list[int]:
        if value:
            raise ValueError("Вибір додаткових послуг тимчасово недоступний; передайте порожній список [].")
        return value


class BookingCancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=255)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_id: int
    user_id: int
    check_in_date: date
    check_out_date: date
    nights: int
    status: str
    expires_at: datetime | None
    remaining_seconds: int
    total_amount: Decimal
    created_at: datetime
    unit: UnitResponse

    @classmethod
    def from_booking(cls, booking: Booking, *, now_utc: datetime) -> "BookingResponse":
        nights = (booking.check_out_date - booking.check_in_date).days
        remaining = 0
        if booking.status == "hold" and booking.expires_at is not None:
            remaining = max(0, int((booking.expires_at - now_utc).total_seconds()))

        return cls(
            id=booking.id,
            unit_id=booking.unit_id,
            user_id=booking.user_id,
            check_in_date=booking.check_in_date,
            check_out_date=booking.check_out_date,
            nights=nights,
            status=booking.status,
            expires_at=booking.expires_at,
            remaining_seconds=remaining,
            total_amount=booking.total_amount,
            created_at=booking.created_at,
            unit=UnitResponse.from_unit(booking.unit),
        )
