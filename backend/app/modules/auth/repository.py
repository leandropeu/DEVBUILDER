from sqlalchemy import select

from app.db.models import User
from app.db.session import SessionFactory


class UserRepository:
    async def get_by_email(self, email: str) -> User | None:
        async with SessionFactory() as session:
            result = await session.execute(select(User).where(User.email == email))
            return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        async with SessionFactory() as session:
            return await session.get(User, user_id)

    async def create(self, *, email: str, password_hash: str) -> User:
        async with SessionFactory() as session:
            user = User(email=email, password_hash=password_hash)
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user


user_repository = UserRepository()

