from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models import User
from app.repositories.booking_repo import BookingRepository
from app.repositories.payment_repo import PaymentRepository
from app.schemas.payment import (
    MockWebhookRequest,
    MockWebhookResponse,
    PaymentTransactionResponse,
)


class PaymentService:
    @staticmethod
    async def initiate_payment(
        session: AsyncSession,
        *,
        booking_id: int,
        current_user: User,
    ) -> PaymentTransactionResponse:
        booking = await BookingRepository.get_by_id_for_update(session, booking_id)
        if booking is None:
            raise AppException(
                status_code=404,
                code="BOOKING_NOT_FOUND",
                title="Бронювання не знайдено",
                detail=f"Бронювання з id={booking_id} не знайдено.",
            )
        if booking.user_id != current_user.id:
            raise AppException(
                status_code=403,
                code="FORBIDDEN",
                title="Доступ заборонено",
                detail="Оплачувати можна лише власне бронювання.",
            )
        if booking.status == "confirmed":
            raise AppException(
                status_code=409,
                code="BOOKING_ALREADY_CONFIRMED",
                title="Бронювання вже оплачене",
                detail="Це бронювання вже підтверджене.",
            )
        if booking.status != "hold":
            raise AppException(
                status_code=409,
                code="BOOKING_NOT_PAYABLE",
                title="Оплата неможлива",
                detail=f"Неможливо оплатити бронювання у статусі '{booking.status}'.",
            )

        now_db = await BookingRepository.get_db_now(session)
        if booking.expires_at is None or booking.expires_at <= now_db:
            booking.status = "expired"
            await BookingRepository.add_audit_log(
                session,
                booking_id=booking.id,
                changed_by_user_id=current_user.id,
                old_status="hold",
                new_status="expired",
                reason="Термін утримання (15 хв) минув перед ініціацією оплати",
            )
            await session.commit()
            raise AppException(
                status_code=409,
                code="HOLD_EXPIRED",
                title="Час утримання вичерпано",
                detail="15-хвилинне утримання (hold) уже завершилося. Створіть нове бронювання.",
            )

        # Ідемпотентність: якщо вже є активна pending-транзакція, повертаємо її без дублю.
        existing_pending = await PaymentRepository.get_pending_for_booking(session, booking.id)
        if existing_pending is not None:
            await session.commit()
            return PaymentTransactionResponse.model_validate(existing_pending)

        tx = await PaymentRepository.create_pending(
            session,
            booking_id=booking.id,
            amount=booking.total_amount,
        )
        await session.commit()
        await session.refresh(tx)
        return PaymentTransactionResponse.model_validate(tx)

    @staticmethod
    async def process_mock_webhook(
        session: AsyncSession,
        *,
        current_user: User,
        payload: MockWebhookRequest,
    ) -> MockWebhookResponse:
        tx = await PaymentRepository.get_by_ref_for_update(session, payload.transaction_ref)
        if tx is None:
            raise AppException(
                status_code=404,
                code="PAYMENT_NOT_FOUND",
                title="Платіжну транзакцію не знайдено",
                detail="Транзакцію з таким transaction_ref не знайдено.",
            )

        booking = await BookingRepository.get_by_id_for_update(session, tx.booking_id)
        if booking is None:
            raise AppException(
                status_code=404,
                code="BOOKING_NOT_FOUND",
                title="Бронювання не знайдено",
                detail="Пов'язане бронювання не знайдено.",
            )
        if booking.user_id != current_user.id:
            raise AppException(
                status_code=403,
                code="FORBIDDEN",
                title="Доступ заборонено",
                detail="Ви не є власником цього платежу.",
            )

        # Ідемпотентність повторного вебхуку для того самого результату.
        if tx.status == "completed" and payload.outcome == "success":
            await session.commit()
            return MockWebhookResponse(
                transaction=PaymentTransactionResponse.model_validate(tx),
                booking_status=booking.status,
            )
        if tx.status == "failed" and payload.outcome == "fail":
            await session.commit()
            return MockWebhookResponse(
                transaction=PaymentTransactionResponse.model_validate(tx),
                booking_status=booking.status,
            )
        if tx.status != "pending":
            await session.rollback()
            raise AppException(
                status_code=409,
                code="PAYMENT_ALREADY_PROCESSED",
                title="Транзакцію вже оброблено",
                detail=f"Транзакція вже має фінальний статус '{tx.status}'.",
            )

        if payload.outcome == "fail":
            tx.status = "failed"
            tx.failure_reason = payload.failure_reason or "Оплату відхилено імітатором банку."
            await session.commit()
            await session.refresh(tx)
            return MockWebhookResponse(
                transaction=PaymentTransactionResponse.model_validate(tx),
                booking_status=booking.status,
            )

        # Обробка успішного підтвердження банком в одній транзакції БД.
        now_db = await BookingRepository.get_db_now(session)
        if booking.status == "cancelled":
            tx.status = "failed"
            tx.failure_reason = "Бронювання вже скасовано."
            await session.commit()
            raise AppException(
                status_code=409,
                code="BOOKING_NOT_PAYABLE",
                title="Бронювання скасовано",
                detail="Неможливо підтвердити оплату для скасованого бронювання.",
            )
        if booking.status == "expired":
            tx.status = "failed"
            tx.failure_reason = "Термін утримання (hold) вичерпано."
            await session.commit()
            raise AppException(
                status_code=409,
                code="HOLD_EXPIRED",
                title="Час утримання вичерпано",
                detail="15-хвилинне утримання (hold) уже завершилося.",
            )
        if booking.status != "hold":
            tx.status = "failed"
            tx.failure_reason = f"Неприпустимий статус бронювання '{booking.status}'."
            await session.commit()
            raise AppException(
                status_code=409,
                code="BOOKING_NOT_PAYABLE",
                title="Оплата неможлива",
                detail=f"Неможливо підтвердити бронювання у статусі '{booking.status}'.",
            )

        if booking.expires_at is None or booking.expires_at <= now_db:
            booking.status = "expired"
            tx.status = "failed"
            tx.failure_reason = "Час утримання (15 хв) вичерпано до моменту оплати."
            await BookingRepository.add_audit_log(
                session,
                booking_id=booking.id,
                changed_by_user_id=current_user.id,
                old_status="hold",
                new_status="expired",
                reason="Прострочений hold виявлено під час mock-webhook оплати",
            )
            await session.commit()
            raise AppException(
                status_code=409,
                code="HOLD_EXPIRED",
                title="Час утримання вичерпано",
                detail="15-хвилинне утримання (hold) спливло до підтвердження оплати.",
            )

        tx.status = "completed"
        tx.failure_reason = None
        booking.status = "confirmed"
        booking.expires_at = None
        await BookingRepository.add_audit_log(
            session,
            booking_id=booking.id,
            changed_by_user_id=current_user.id,
            old_status="hold",
            new_status="confirmed",
            reason="Оплату підтверджено тестовим шлюзом (mock-webhook)",
        )
        await session.commit()
        await session.refresh(tx)
        return MockWebhookResponse(
            transaction=PaymentTransactionResponse.model_validate(tx),
            booking_status=booking.status,
        )
