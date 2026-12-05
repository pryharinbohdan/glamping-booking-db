from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db_session
from app.core.deps import require_manager
from app.schemas.catalog import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
    DeleteResultResponse,
    LocationCreateRequest,
    LocationResponse,
    LocationUpdateRequest,
    UnitCreateRequest,
    UnitResponse,
    UnitUpdateRequest,
)
from app.schemas.common import PaginatedResponse, SortOrder
from app.services.manager_catalog_service import ManagerCatalogService

# Усі ендпоінти цього роутера закриті залежністю require_manager (401/403).
router = APIRouter(
    prefix="/manager",
    tags=["manager-catalog"],
    dependencies=[Depends(require_manager)],
)


@router.get("/locations", response_model=PaginatedResponse[LocationResponse])
async def manager_list_locations(
    include_inactive: bool = Query(default=True),
    search: str | None = Query(default=None, max_length=100),
    region: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[LocationResponse]:
    return await ManagerCatalogService.list_locations(
        session,
        include_inactive=include_inactive,
        search=search,
        region=region,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/locations", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
async def manager_create_location(
    payload: LocationCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> LocationResponse:
    return await ManagerCatalogService.create_location(session, payload)


@router.patch("/locations/{location_id}", response_model=LocationResponse)
async def manager_update_location(
    location_id: int,
    payload: LocationUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> LocationResponse:
    return await ManagerCatalogService.update_location(session, location_id, payload)


@router.delete("/locations/{location_id}", response_model=DeleteResultResponse)
async def manager_delete_location(
    location_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> DeleteResultResponse:
    return await ManagerCatalogService.delete_location(session, location_id)


@router.get("/categories", response_model=PaginatedResponse[CategoryResponse])
async def manager_list_categories(
    include_inactive: bool = Query(default=True),
    min_capacity: int | None = Query(default=None, ge=1, le=50),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[CategoryResponse]:
    return await ManagerCatalogService.list_categories(
        session,
        include_inactive=include_inactive,
        min_capacity=min_capacity,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def manager_create_category(
    payload: CategoryCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> CategoryResponse:
    return await ManagerCatalogService.create_category(session, payload)


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
async def manager_update_category(
    category_id: int,
    payload: CategoryUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> CategoryResponse:
    return await ManagerCatalogService.update_category(session, category_id, payload)


@router.delete("/categories/{category_id}", response_model=DeleteResultResponse)
async def manager_delete_category(
    category_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> DeleteResultResponse:
    return await ManagerCatalogService.delete_category(session, category_id)


@router.get("/units", response_model=PaginatedResponse[UnitResponse])
async def manager_list_units(
    include_inactive: bool = Query(default=True),
    location_id: int | None = Query(default=None, ge=1),
    category_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_order: SortOrder = Query(default="asc"),
    session: AsyncSession = Depends(get_db_session),
) -> PaginatedResponse[UnitResponse]:
    return await ManagerCatalogService.list_units(
        session,
        include_inactive=include_inactive,
        location_id=location_id,
        category_id=category_id,
        search=search,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/units", response_model=UnitResponse, status_code=status.HTTP_201_CREATED)
async def manager_create_unit(
    payload: UnitCreateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UnitResponse:
    return await ManagerCatalogService.create_unit(session, payload)


@router.patch("/units/{unit_id}", response_model=UnitResponse)
async def manager_update_unit(
    unit_id: int,
    payload: UnitUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UnitResponse:
    return await ManagerCatalogService.update_unit(session, unit_id, payload)


@router.delete("/units/{unit_id}", response_model=DeleteResultResponse)
async def manager_delete_unit(
    unit_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> DeleteResultResponse:
    return await ManagerCatalogService.delete_unit(session, unit_id)
