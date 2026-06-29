import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from sqlalchemy import select

from db_models import TaskModel, UserModel
from services.task_runner import TaskRunner, TaskService
from services.user_service import UserService


class TestTaskRunner:
    @pytest.mark.asyncio
    async def test_run_single_task_success(self, db_session):
        user = (await db_session.execute(
            select(UserModel).where(UserModel.username == "alice")
        )).scalar_one()
        task = TaskModel(user_id=user.id, time="12:00", action="sync", target="/data/x")
        db_session.add(task)
        await db_session.commit()

        service = UserService(db_session)
        runner = TaskRunner(service)
        tasks = await TaskService(db_session).list_tasks()
        results = await runner.run_tasks(tasks, target_time="12:00")
        assert len(results) == 1
        assert results[0].success is True

    @pytest.mark.asyncio
    async def test_run_skips_non_matching_time(self, db_session):
        user = (await db_session.execute(
            select(UserModel).where(UserModel.username == "alice")
        )).scalar_one()
        task = TaskModel(user_id=user.id, time="12:00", action="sync", target="/data/x")
        db_session.add(task)
        await db_session.commit()

        service = UserService(db_session)
        runner = TaskRunner(service)
        tasks = await TaskService(db_session).list_tasks()
        results = await runner.run_tasks(tasks, target_time="09:00")
        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_quota_enforcement(self, db_session):
        user = (await db_session.execute(
            select(UserModel).where(UserModel.username == "alice")
        )).scalar_one()
        task = TaskModel(user_id=user.id, time="12:00", action="sync", target="/data/x")
        db_session.add(task)
        await db_session.commit()

        service = UserService(db_session)
        runner = TaskRunner(service)
        tasks = await TaskService(db_session).list_tasks()

        for _ in range(3):
            await runner.run_tasks(tasks, target_time="12:00")
        results = await runner.run_tasks(tasks, target_time="12:00")
        assert results[0].success is False
        assert "exceeded quota" in results[0].message

    @pytest.mark.asyncio
    async def test_unknown_action_returns_failure(self, db_session):
        user = (await db_session.execute(
            select(UserModel).where(UserModel.username == "alice")
        )).scalar_one()
        task = TaskModel(user_id=user.id, time="12:00", action="nonexistent", target="/x")
        db_session.add(task)
        await db_session.commit()

        service = UserService(db_session)
        runner = TaskRunner(service)
        tasks = await TaskService(db_session).list_tasks()
        results = await runner.run_tasks(tasks, target_time="12:00")
        assert results[0].success is False
        assert "No executor" in results[0].message

    @pytest.mark.asyncio
    async def test_record_execution_on_success(self, db_session):
        user = (await db_session.execute(
            select(UserModel).where(UserModel.username == "alice")
        )).scalar_one()
        task = TaskModel(user_id=user.id, time="12:00", action="sync", target="/data/x")
        db_session.add(task)
        await db_session.commit()

        service = UserService(db_session)
        runner = TaskRunner(service)
        tasks = await TaskService(db_session).list_tasks()
        await runner.run_tasks(tasks, target_time="12:00")
        updated_user = await service.get_user("alice")
        assert updated_user.executed == 1
