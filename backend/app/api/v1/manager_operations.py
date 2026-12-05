from datetime import date

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.deps import require_manager
from app.models import User
from app.schemas.booking import BookingCancelRequest, BookingStatus
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.manager import (
    BookingAuditLogResponse,
    ManagerBookingResponse,
    ManagerReportSummaryResponse,
)
from app.services.booking_service import BookingService
from app.services.report_service import ReportService

router = APIRouter(
    prefix="/manager",
    tags=["manager-operations"],
    dependencies=[Depends(require_manager)],
)


@router.get("/bookings", response_model=PaginatedResponse[ManagerBookingResponse])
async def manager_list_bookings(
    booking_status: BookingStatus | None = Query(default=None, alias="status"),
    unit_id: int | None = Query(default=None, ge=1),
    user_id: int | None = Query(default=None, ge=1),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: SortOrder = Query(default="desc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[ManagerBookingResponse]:
    return await BookingService.list_manager_bookings(
        session,
        status=booking_status,
        unit_id=unit_id,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/bookings/{booking_id}/cancel", response_model=ManagerBookingResponse)
async def manager_cancel_booking(
    booking_id: int,
    payload: BookingCancelRequest | None = Body(default=None),
    current_manager: User = Depends(require_manager),
    session: AsyncSession = Depends(get_db_session),
) -> ManagerBookingResponse:
    return await BookingService.cancel_booking(
        session,
        booking_id=booking_id,
        actor=current_manager,
        payload=payload,
        as_manager=True,
    )


@router.get("/audit-logs", response_model=PaginatedResponse[BookingAuditLogResponse])
async def manager_list_audit_logs(
    booking_id: int | None = Query(default=None, ge=1),
    new_status: BookingStatus | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: SortOrder = Query(default="desc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[BookingAuditLogResponse]:
    return await BookingService.list_audit_logs(
        session,
        booking_id=booking_id,
        new_status=new_status,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/reports/summary", response_model=ManagerReportSummaryResponse)
async def manager_report_summary(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> ManagerReportSummaryResponse:
    return await ReportService.get_summary(
        session,
        date_from=date_from,
        date_to=date_to,
    )
