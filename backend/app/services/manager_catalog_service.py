from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models import Category, Location, Unit
from app.repositories.catalog_repo import CatalogRepository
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


class ManagerCatalogService:
    # ---------- LOCATIONS ----------
    @staticmethod
    async def list_locations(
        session: AsyncSession,
        *,
        include_inactive: bool,
        search: str | None,
        region: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[LocationResponse]:
        items, total = await CatalogRepository.list_locations(
            session,
            include_inactive=include_inactive,
            search=search,
            region=region,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[LocationResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def create_location(session: AsyncSession, payload: LocationCreateRequest) -> LocationResponse:
        location = Location(**payload.model_dump())
        session.add(location)
        await session.commit()
        await session.refresh(location)
        return LocationResponse.model_validate(location)

    @staticmethod
    async def update_location(
        session: AsyncSession,
        location_id: int,
        payload: LocationUpdateRequest,
    ) -> LocationResponse:
        location = await CatalogRepository.get_location_by_id(session, location_id)
        if location is None:
            raise AppException(
                status_code=404,
                code="LOCATION_NOT_FOUND",
                title="Локацію не знайдено",
                detail=f"Локацію з id={location_id} не знайдено.",
            )
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(location, field, value)
        await session.commit()
        await session.refresh(location)
        return LocationResponse.model_validate(location)

    @staticmethod
    async def delete_location(session: AsyncSession, location_id: int) -> DeleteResultResponse:
        location = await CatalogRepository.get_location_by_id(session, location_id)
        if location is None:
            raise AppException(
                status_code=404,
                code="LOCATION_NOT_FOUND",
                title="Локацію не знайдено",
                detail=f"Локацію з id={location_id} не знайдено.",
            )
        # Гібридне видалення (D-012): без залежних юнітів видаляємо фізично, із юнітами — деактивуємо.
        if await CatalogRepository.location_has_units(session, location_id):
            location.is_active = False
            await session.commit()
            return DeleteResultResponse(
                id=location_id,
                action="deactivated",
                message="Локацію деактивовано, оскільки до неї прив'язані будиночки.",
            )
        await session.delete(location)
        await session.commit()
        return DeleteResultResponse(
            id=location_id,
            action="deleted",
            message="Локацію фізично видалено з бази даних.",
        )

    # ---------- CATEGORIES ----------
    @staticmethod
    async def list_categories(
        session: AsyncSession,
        *,
        include_inactive: bool,
        min_capacity: int | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[CategoryResponse]:
        items, total = await CatalogRepository.list_categories(
            session,
            include_inactive=include_inactive,
            min_capacity=min_capacity,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[CategoryResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def create_category(session: AsyncSession, payload: CategoryCreateRequest) -> CategoryResponse:
        category = Category(**payload.model_dump())
        session.add(category)
        await session.commit()
        await session.refresh(category)
        return CategoryResponse.model_validate(category)

    @staticmethod
    async def update_category(
        session: AsyncSession,
        category_id: int,
        payload: CategoryUpdateRequest,
    ) -> CategoryResponse:
        category = await CatalogRepository.get_category_by_id(session, category_id)
        if category is None:
            raise AppException(
                status_code=404,
                code="CATEGORY_NOT_FOUND",
                title="Категорію не знайдено",
                detail=f"Категорію з id={category_id} не знайдено.",
            )
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(category, field, value)
        await session.commit()
        await session.refresh(category)
        return CategoryResponse.model_validate(category)

    @staticmethod
    async def delete_category(session: AsyncSession, category_id: int) -> DeleteResultResponse:
        category = await CatalogRepository.get_category_by_id(session, category_id)
        if category is None:
            raise AppException(
                status_code=404,
                code="CATEGORY_NOT_FOUND",
                title="Категорію не знайдено",
                detail=f"Категорію з id={category_id} не знайдено.",
            )
        if await CatalogRepository.category_has_units(session, category_id):
            category.is_active = False
            await session.commit()
            return DeleteResultResponse(
                id=category_id,
                action="deactivated",
                message="Категорію деактивовано, оскільки до неї прив'язані будиночки.",
            )
        await session.delete(category)
        await session.commit()
        return DeleteResultResponse(
            id=category_id,
            action="deleted",
            message="Категорію фізично видалено з бази даних.",
        )

    # ---------- UNITS ----------
    @staticmethod
    async def list_units(
        session: AsyncSession,
        *,
        include_inactive: bool,
        location_id: int | None,
        category_id: int | None,
        search: str | None,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: SortOrder,
    ) -> PaginatedResponse[UnitResponse]:
        items, total = await CatalogRepository.list_units(
            session,
            include_inactive=include_inactive,
            location_id=location_id,
            category_id=category_id,
            guests=None,
            min_price=None,
            max_price=None,
            search=search,
            check_in_dt=None,
            check_out_dt=None,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[UnitResponse.from_unit(unit) for unit in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    async def create_unit(session: AsyncSession, payload: UnitCreateRequest) -> UnitResponse:
        if await CatalogRepository.get_location_by_id(session, payload.location_id) is None:
            raise AppException(
                status_code=404,
                code="LOCATION_NOT_FOUND",
                title="Локацію не знайдено",
                detail=f"Локацію з id={payload.location_id} не знайдено.",
            )
        if await CatalogRepository.get_category_by_id(session, payload.category_id) is None:
            raise AppException(
                status_code=404,
                code="CATEGORY_NOT_FOUND",
                title="Категорію не знайдено",
                detail=f"Категорію з id={payload.category_id} не знайдено.",
            )

        unit = Unit(**payload.model_dump())
        session.add(unit)
        await session.commit()
        loaded = await CatalogRepository.get_unit_by_id(session, unit.id, only_active=False)
        if loaded is None:
            raise AppException(
                status_code=500,
                code="UNIT_LOAD_FAILED",
                title="Помилка завантаження юніта",
                detail="Не вдалося завантажити створений юніт.",
            )
        return UnitResponse.from_unit(loaded)

    @staticmethod
    async def update_unit(
        session: AsyncSession,
        unit_id: int,
        payload: UnitUpdateRequest,
    ) -> UnitResponse:
        unit = await CatalogRepository.get_unit_by_id(session, unit_id, only_active=False)
        if unit is None:
            raise AppException(
                status_code=404,
                code="UNIT_NOT_FOUND",
                title="Будиночок не знайдено",
                detail=f"Юніт з id={unit_id} не знайдено.",
            )

        updates = payload.model_dump(exclude_unset=True)
        if "location_id" in updates:
            if await CatalogRepository.get_location_by_id(session, updates["location_id"]) is None:
                raise AppException(
                    status_code=404,
                    code="LOCATION_NOT_FOUND",
                    title="Локацію не знайдено",
                    detail=f"Локацію з id={updates['location_id']} не знайдено.",
                )
        if "category_id" in updates:
            if await CatalogRepository.get_category_by_id(session, updates["category_id"]) is None:
                raise AppException(
                    status_code=404,
                    code="CATEGORY_NOT_FOUND",
                    title="Категорію не знайдено",
                    detail=f"Категорію з id={updates['category_id']} не знайдено.",
                )

        for field, value in updates.items():
            setattr(unit, field, value)

        await session.commit()
        loaded = await CatalogRepository.get_unit_by_id(session, unit_id, only_active=False)
        if loaded is None:
            raise AppException(
                status_code=500,
                code="UNIT_LOAD_FAILED",
                title="Помилка завантаження юніта",
                detail="Не вдалося завантажити оновлений юніт.",
            )
        return UnitResponse.from_unit(loaded)

    @staticmethod
    async def delete_unit(session: AsyncSession, unit_id: int) -> DeleteResultResponse:
        unit = await CatalogRepository.get_unit_by_id(session, unit_id, only_active=False)
        if unit is None:
            raise AppException(
                status_code=404,
                code="UNIT_NOT_FOUND",
                title="Будиночок не знайдено",
                detail=f"Юніт з id={unit_id} не знайдено.",
            )
        # Гібридне видалення (D-012): без історії бронювань видаляємо фізично, із бронюваннями — деактивуємо.
        if await CatalogRepository.unit_has_bookings(session, unit_id):
            unit.is_active = False
            await session.commit()
            return DeleteResultResponse(
                id=unit_id,
                action="deactivated",
                message="Юніт деактивовано, оскільки в нього вже є історія бронювань.",
            )
        await session.delete(unit)
        await session.commit()
        return DeleteResultResponse(
            id=unit_id,
            action="deleted",
            message="Юніт фізично видалено з бази даних.",
        )
