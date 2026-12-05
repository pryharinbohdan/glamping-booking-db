from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.deps import get_current_user
from app.models import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingCreateRequest,
    BookingResponse,
    BookingStatus,
)
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.payment import PaymentTransactionResponse
from app.services.booking_service import BookingService
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    payload: BookingCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> BookingResponse:
    return await BookingService.create_hold(session, current_user=current_user, payload=payload)


# Важливо: /my має бути оголошений ДО /{booking_id}, щоб 'my' не парсилось як int.
@router.get("/my", response_model=PaginatedResponse[BookingResponse])
async def list_my_bookings(
    booking_status: BookingStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: SortOrder = Query(default="desc"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[BookingResponse]:
    return await BookingService.list_my_bookings(
        session,
        current_user=current_user,
        status=booking_status,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> BookingResponse:
    return await BookingService.get_booking_detail(
        session,
        booking_id=booking_id,
        current_user=current_user,
    )


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int,
    payload: BookingCancelRequest | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> BookingResponse:
    return await BookingService.cancel_booking(
        session,
        booking_id=booking_id,
        actor=current_user,
        payload=payload,
        as_manager=False,
    )


@router.post(
    "/{booking_id}/payments",
    response_model=PaymentTransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def initiate_booking_payment(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PaymentTransactionResponse:
    return await PaymentService.initiate_payment(
        session,
        booking_id=booking_id,
        current_user=current_user,
    )
