from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.schemas.catalog import CategoryResponse, LocationResponse, UnitResponse
from app.schemas.common import PaginatedResponse, SortOrder
from app.services.catalog_service import CatalogService

router = APIRouter(tags=["catalog"])


@router.get("/locations", response_model=PaginatedResponse[LocationResponse])
async def list_locations(
    search: str | None = Query(default=None, max_length=100),
    region: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="name"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[LocationResponse]:
    return await CatalogService.list_public_locations(
        session,
        search=search,
        region=region,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/categories", response_model=PaginatedResponse[CategoryResponse])
async def list_categories(
    min_capacity: int | None = Query(default=None, ge=1, le=50),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="base_price_per_night"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[CategoryResponse]:
    return await CatalogService.list_public_categories(
        session,
        min_capacity=min_capacity,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/units", response_model=PaginatedResponse[UnitResponse])
async def list_units(
    location_id: int | None = Query(default=None, ge=1),
    category_id: int | None = Query(default=None, ge=1),
    guests: int | None = Query(default=None, ge=1, le=50),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    search: str | None = Query(default=None, max_length=100),
    check_in_date: date | None = Query(default=None),
    check_out_date: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[UnitResponse]:
    return await CatalogService.list_public_units(
        session,
        location_id=location_id,
        category_id=category_id,
        guests=guests,
        min_price=min_price,
        max_price=max_price,
        search=search,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/units/{unit_id}", response_model=UnitResponse)
async def get_unit(
    unit_id: int,
    check_in_date: date | None = Query(default=None),
    check_out_date: date | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> UnitResponse:
    return await CatalogService.get_public_unit(
        session,
        unit_id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
    )
