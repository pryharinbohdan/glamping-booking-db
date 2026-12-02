from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TSTZRANGE, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("check_out_date > check_in_date", name="ck_bookings_valid_dates"),
        CheckConstraint(
            "status IN ('hold', 'confirmed', 'expired', 'cancelled')",
            name="ck_bookings_valid_status",
        ),
        CheckConstraint("total_amount >= 0", name="ck_bookings_non_negative_amount"),
        Index("ix_bookings_unit_status_expires", "unit_id", "status", "expires_at"),
        Index("ix_bookings_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    unit_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("units.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    check_in_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_out_date: Mapped[date] = mapped_column(Date, nullable=False)
    # Напіввідкритий інтервал [заїзд 14:00, виїзд 12:00) за Europe/Kyiv для індексу EXCLUDE USING gist.
    stay_period: Mapped[object] = mapped_column(TSTZRANGE, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'hold'")
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Ціна фіксується в момент бронювання та не залежить від подальших змін тарифу категорії.
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    unit: Mapped["Unit"] = relationship(back_populates="bookings")
    user: Mapped["User"] = relationship(back_populates="bookings")
    extra_services: Mapped[list["BookingExtraService"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan"
    )
    payment_transactions: Mapped[list["PaymentTransaction"]] = relationship(
        back_populates="booking"
    )
    audit_logs: Mapped[list["BookingAuditLog"]] = relationship(back_populates="booking")


class ExtraService(Base):
    __tablename__ = "extra_services"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_extra_services_non_negative_price"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    booking_links: Mapped[list["BookingExtraService"]] = relationship(
        back_populates="extra_service"
    )


class BookingExtraService(Base):
    __tablename__ = "booking_extra_services"
    __table_args__ = (
        UniqueConstraint("booking_id", "extra_service_id", name="uq_booking_extra_service_pair"),
        CheckConstraint("quantity > 0", name="ck_booking_extra_services_positive_qty"),
        CheckConstraint("price_at_booking >= 0", name="ck_booking_extra_services_non_negative_price"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False
    )
    extra_service_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("extra_services.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    price_at_booking: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    booking: Mapped["Booking"] = relationship(back_populates="extra_services")
    extra_service: Mapped["ExtraService"] = relationship(back_populates="booking_links")


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="ck_payment_transactions_valid_status",
        ),
        CheckConstraint("amount > 0", name="ck_payment_transactions_positive_amount"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("bookings.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Публічний UUID-референс для mock-шлюзу, щоб не світити назовні послідовний id таблиці.
    transaction_ref: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'pending'")
    )
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'mock'")
    )
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    booking: Mapped["Booking"] = relationship(back_populates="payment_transactions")


class BookingAuditLog(Base):
    __tablename__ = "booking_audit_logs"
    __table_args__ = (
        CheckConstraint(
            "new_status IN ('hold', 'confirmed', 'expired', 'cancelled')",
            name="ck_audit_valid_new_status",
        ),
        CheckConstraint(
            "old_status IS NULL OR old_status IN ('hold', 'confirmed', 'expired', 'cancelled')",
            name="ck_audit_valid_old_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("bookings.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    changed_by_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    old_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    booking: Mapped["Booking"] = relationship(back_populates="audit_logs")
    changed_by_user: Mapped["User | None"] = relationship(back_populates="audit_actions")
