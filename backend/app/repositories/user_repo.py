from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Role, User


class UserRepository:
    @staticmethod
    async def get_by_id_with_role(session: AsyncSession, user_id: int) -> User | None:
        # Явний selectinload обов'язковий в async SQLAlchemy, щоб звернення до user.role не викликало MissingGreenlet.
        stmt = select(User).options(selectinload(User.role)).where(User.id == user_id)
        return await session.scalar(stmt)

    @staticmethod
    async def get_by_email_with_role(session: AsyncSession, email: str) -> User | None:
        stmt = select(User).options(selectinload(User.role)).where(User.email == email)
        return await session.scalar(stmt)

    @staticmethod
    async def get_role_by_name(session: AsyncSession, role_name: str) -> Role | None:
        stmt = select(Role).where(Role.name == role_name)
        return await session.scalar(stmt)

    @staticmethod
    async def create_user(
        session: AsyncSession,
        *,
        role: Role,
        email: str,
        password_hash: str,
        full_name: str,
        phone: str | None,
    ) -> User:
        user = User(
            role_id=role.id,
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            phone=phone,
            is_active=True,
        )
        user.role = role
        session.add(user)
        await session.flush()
        return user
