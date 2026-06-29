import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from services.user_service import UserService
from db_models import UserModel


class TestUserService:
    @pytest.mark.asyncio
    async def test_list_users_returns_initial_users(self, db_session):
        service = UserService(db_session)
        users = await service.list_users()
        usernames = {u.username for u in users}
        assert "alice" in usernames
        assert "bob" in usernames

    @pytest.mark.asyncio
    async def test_get_user_exists(self, db_session):
        service = UserService(db_session)
        user = await service.get_user("alice")
        assert user is not None
        assert user.quota == 3
        assert user.executed == 0

    @pytest.mark.asyncio
    async def test_get_user_not_exists(self, db_session):
        service = UserService(db_session)
        assert await service.get_user("unknown") is None

    @pytest.mark.asyncio
    async def test_add_user_success(self, db_session):
        service = UserService(db_session)
        user = await service.add_user("charlie", 10)
        assert user.quota == 10
        assert user.executed == 0
        assert await service.get_user("charlie") is not None

    @pytest.mark.asyncio
    async def test_add_user_duplicate_raises(self, db_session):
        service = UserService(db_session)
        with pytest.raises(ValueError, match="already exists"):
            await service.add_user("alice", 5)

    @pytest.mark.asyncio
    async def test_can_execute_within_quota(self, db_session):
        service = UserService(db_session)
        assert await service.can_execute("alice") is True

    @pytest.mark.asyncio
    async def test_can_execute_unknown_user(self, db_session):
        service = UserService(db_session)
        assert await service.can_execute("unknown") is False

    @pytest.mark.asyncio
    async def test_can_execute_at_quota_limit(self, db_session):
        service = UserService(db_session)
        for _ in range(3):
            await service.record_execution("alice")
        assert await service.can_execute("alice") is False

    @pytest.mark.asyncio
    async def test_record_execution_increments(self, db_session):
        service = UserService(db_session)
        await service.record_execution("alice")
        await service.record_execution("alice")
        user = await service.get_user("alice")
        assert user.executed == 2

    @pytest.mark.asyncio
    async def test_record_execution_unknown_user_raises(self, db_session):
        service = UserService(db_session)
        with pytest.raises(ValueError, match="Unknown"):
            await service.record_execution("unknown")

    @pytest.mark.asyncio
    async def test_reset_all_quotas(self, db_session):
        service = UserService(db_session)
        await service.record_execution("alice")
        await service.record_execution("bob")
        await service.reset_all_quotas()
        assert (await service.get_user("alice")).executed == 0
        assert (await service.get_user("bob")).executed == 0
