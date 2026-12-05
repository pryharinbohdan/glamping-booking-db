from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PaymentTransaction


class PaymentRepository:
    @staticmethod
    async def get_pending_for_booking(
        session: AsyncSession,
        booking_id: int,
    ) -> PaymentTransaction | None:
        stmt = (
            select(PaymentTransaction)
            .where(
                PaymentTransaction.booking_id == booking_id,
                PaymentTransaction.status == "pending",
            )
            .order_by(PaymentTransaction.id.desc())
        )
        return await session.scalar(stmt)

    @staticmethod
    async def create_pending(
        session: AsyncSession,
        *,
        booking_id: int,
        amount: Decimal,
    ) -> PaymentTransaction:
        tx = PaymentTransaction(
            booking_id=booking_id,
            amount=amount,
            status="pending",
            provider="mock",
        )
        session.add(tx)
        await session.flush()
        return tx

    @staticmethod
    async def get_by_ref_for_update(
        session: AsyncSession,
        transaction_ref: uuid.UUID,
    ) -> PaymentTransaction | None:
        stmt = (
            select(PaymentTransaction)
            .where(PaymentTransaction.transaction_ref == transaction_ref)
            .with_for_update()
        )
        return await session.scalar(stmt)
