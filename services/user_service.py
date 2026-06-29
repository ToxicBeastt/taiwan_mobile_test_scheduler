import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db_models import UserModel
from models import UserQuota

logger = logging.getLogger(__name__)


class UserService:
    """Manages users and their daily task quotas via PostgreSQL."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user(self, username: str) -> UserModel | None:
        stmt = select(UserModel).where(UserModel.username == username)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_users(self) -> list[UserModel]:
        stmt = select(UserModel)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add_user(self, username: str, quota: int) -> UserModel:
        existing = await self.get_user(username)
        if existing is not None:
            raise ValueError(f"User '{username}' already exists")
        user = UserModel(username=username, quota=quota)
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(user)
        logger.info("User '%s' added with quota %d", username, quota)
        return user

    async def seed_default_users(self) -> None:
        defaults = [("alice", 3), ("bob", 5)]
        for username, quota in defaults:
            existing = await self.get_user(username)
            if existing is None:
                user = UserModel(username=username, quota=quota)
                self._session.add(user)
                logger.info("Seeded user '%s' with quota %d", username, quota)
        await self._session.commit()

    async def can_execute(self, username: str) -> bool:
        user = await self.get_user(username)
        if user is None:
            logger.warning("Unknown user '%s'", username)
            return False
        if user.executed >= user.quota:
            logger.warning(
                "User '%s' has exceeded quota (%d/%d)",
                username,
                user.executed,
                user.quota,
            )
            return False
        return True

    async def record_execution(self, username: str) -> None:
        user = await self.get_user(username)
        if user is None:
            raise ValueError(f"Unknown user '{username}'")
        user.executed += 1
        await self._session.commit()
        logger.debug(
            "User '%s' execution count: %d/%d",
            username,
            user.executed,
            user.quota,
        )

    async def reset_all_quotas(self) -> None:
        from sqlalchemy import update

        stmt = update(UserModel).values(executed=0)
        await self._session.execute(stmt)
        await self._session.commit()
        logger.info("All user quotas have been reset")
