from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.deps import get_current_user
from app.models import User
from app.schemas.payment import MockWebhookRequest, MockWebhookResponse
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/mock-webhook", response_model=MockWebhookResponse)
async def mock_payment_webhook(
    payload: MockWebhookRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> MockWebhookResponse:
    return await PaymentService.process_mock_webhook(
        session,
        current_user=current_user,
        payload=payload,
    )
