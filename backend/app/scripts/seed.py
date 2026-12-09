import asyncio
from decimal import Decimal
import os

from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.models import Category, ExtraService, Location, Role, Unit, User

password_hasher = PasswordHash.recommended()


async def _get_or_create_role(session: AsyncSession, name: str, description: str) -> Role:
    existing = await session.scalar(select(Role).where(Role.name == name))
    if existing is not None:
        return existing

    role = Role(name=name, description=description)
    session.add(role)
    await session.flush()
    return role


async def _ensure_manager_user(session: AsyncSession, manager_role: Role) -> None:
    email = os.getenv("SEED_MANAGER_EMAIL", "manager@glamping.local")
    raw_password = os.getenv("SEED_MANAGER_PASSWORD")
    if not raw_password:
        raise RuntimeError("Задайте SEED_MANAGER_PASSWORD у .env")

    existing = await session.scalar(select(User).where(User.email == email))
    if existing is not None:
        return

    manager = User(
        role_id=manager_role.id,
        email=email,
        password_hash=password_hasher.hash(raw_password),
        full_name="Адміністратор Комплексу",
        phone="+380501234567",
        is_active=True,
    )
    session.add(manager)


async def _get_or_create_location(
    session: AsyncSession, name: str, region: str, address: str, description: str
) -> Location:
    existing = await session.scalar(select(Location).where(Location.name == name))
    if existing is not None:
        return existing

    location = Location(
        name=name,
        region=region,
        address=address,
        description=description,
        is_active=True,
    )
    session.add(location)
    await session.flush()
    return location


async def _get_or_create_category(
    session: AsyncSession,
    name: str,
    base_price_per_night: Decimal,
    capacity: int,
    description: str,
) -> Category:
    existing = await session.scalar(select(Category).where(Category.name == name))
    if existing is not None:
        return existing

    category = Category(
        name=name,
        base_price_per_night=base_price_per_night,
        capacity=capacity,
        description=description,
        is_active=True,
    )
    session.add(category)
    await session.flush()
    return category


async def _ensure_unit(
    session: AsyncSession,
    location: Location,
    category: Category,
    name: str,
    description: str,
    image_path: str,
) -> None:
    existing = await session.scalar(
        select(Unit).where(Unit.location_id == location.id, Unit.name == name)
    )
    if existing is not None:
        return

    unit = Unit(
        location_id=location.id,
        category_id=category.id,
        name=name,
        description=description,
        image_path=image_path,
        is_active=True,
    )
    session.add(unit)


async def _ensure_extra_service(
    session: AsyncSession, name: str, price: Decimal, description: str
) -> None:
    existing = await session.scalar(select(ExtraService).where(ExtraService.name == name))
    if existing is not None:
        return

    service = ExtraService(
        name=name,
        price=price,
        description=description,
        is_active=True,
    )
    session.add(service)


async def run_seed() -> None:
    settings = get_settings()
    # Сидер може запускатися і під власником з контейнера migrate, і окремо.
    db_url = os.getenv("MIGRATION_DATABASE_URL") or settings.DATABASE_URL
    engine = create_async_engine(db_url)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with session_factory() as session:
            # Кожна функція спочатку перевіряє наявність запису, щоб повторний запуск не створював дублів.
            await _get_or_create_role(session, "client", "Клієнт (бронювання та оплата)")
            manager_role = await _get_or_create_role(
                session, "manager", "Менеджер комплексу (довідники, усі броні, аудит)"
            )
            await _ensure_manager_user(session, manager_role)

            pine_forest = await _get_or_create_location(
                session,
                name="Сосновий Бір",
                region="Київська область",
                address="с. Лісове, вул. Соснова, 12",
                description="Тихий екоглемпінг серед соснового лісу біля озера.",
            )
            carpathian_meadow = await _get_or_create_location(
                session,
                name="Карпатська Поляна",
                region="Івано-Франківська область",
                address="смт Верховина, ур. Полонина, 4",
                description="Панорамні будиночки з видом на гірські хребти.",
            )

            safari_tent = await _get_or_create_category(
                session,
                name="Сафарі-тент",
                base_price_per_night=Decimal("1800.00"),
                capacity=2,
                description="Двомісний намет на деревʼяному подіумі з терасою.",
            )
            geodome = await _get_or_create_category(
                session,
                name="Геокупол",
                base_price_per_night=Decimal("2600.00"),
                capacity=2,
                description="Сферичний будиночок із панорамним вікном та каміном.",
            )
            barnhouse = await _get_or_create_category(
                session,
                name="Барнхаус",
                base_price_per_night=Decimal("3500.00"),
                capacity=4,
                description="Сімейний скандинавський будиночок із кухнею та двома спальнями.",
            )

            demo_units = [
                (
                    pine_forest,
                    safari_tent,
                    "Тент «Хвоя-1»",
                    "Затишний сафарі-тент біля берега озера з гамаком.",
                    "/media/units/unit-1.webp",
                ),
                (
                    pine_forest,
                    geodome,
                    "Купол «Зоряний»",
                    "Панорамний геокупол із видом на сосновий ліс.",
                    "/media/units/unit-2.webp",
                ),
                (
                    pine_forest,
                    barnhouse,
                    "Барнхаус «Озерний»",
                    "Просторий будинок для компанії або родини до 4 осіб.",
                    "/media/units/unit-3.webp",
                ),
                (
                    carpathian_meadow,
                    safari_tent,
                    "Тент «Полонина»",
                    "Літній намет на висоті 900 м з індивідуальною зоною барбекю.",
                    "/media/units/unit-4.webp",
                ),
                (
                    carpathian_meadow,
                    geodome,
                    "Купол «Говерла View»",
                    "Теплий геокупол із каміном та оглядовою терасою.",
                    "/media/units/unit-5.webp",
                ),
                (
                    carpathian_meadow,
                    barnhouse,
                    "Барнхаус «Смерека»",
                    "Двокімнатний котедж у сучасному стилі посеред гір.",
                    "/media/units/unit-6.webp",
                ),
            ]
            for location, category, name, description, image_path in demo_units:
                await _ensure_unit(session, location, category, name, description, image_path)

            await _ensure_extra_service(
                session,
                name="Чан на дровах (2 години)",
                price=Decimal("1200.00"),
                description="Гарячий карпатський чан із хвойним екстрактом.",
            )
            await _ensure_extra_service(
                session,
                name="Сніданок у будиночок",
                price=Decimal("350.00"),
                description="Домашній сніданок на двох із локальних продуктів.",
            )
            await _ensure_extra_service(
                session,
                name="Набір дров для каміну",
                price=Decimal("200.00"),
                description="Звʼязка сухих дубових дров і розпалювач.",
            )

            await session.commit()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_seed())
