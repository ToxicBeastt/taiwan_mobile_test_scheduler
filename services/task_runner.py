import logging
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db_models import TaskModel, UserModel
from executors import get_executor
from models import Task, TaskCreate, TaskResult
from services.user_service import UserService

logger = logging.getLogger(__name__)


class TaskService:
    """CRUD operations for scheduled tasks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tasks(self) -> list[TaskModel]:
        stmt = select(TaskModel).options(selectinload(TaskModel.user))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add_task(self, data: TaskCreate) -> TaskModel:
        stmt = select(UserModel).where(UserModel.username == data.user)
        result = await self._session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            raise ValueError(f"User '{data.user}' not found")
        task = TaskModel(
            user_id=user.id,
            time=data.time,
            action=data.action,
            target=data.target,
        )
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        logger.info("Task added: %s %s on %s at %s", data.user, data.action, data.target, data.time)
        return task


class TaskRunner:
    """Orchestrates task execution with quota enforcement."""

    def __init__(self, user_service: UserService) -> None:
        self._user_service = user_service

    async def run_tasks(
        self, tasks: list[TaskModel], target_time: str | None = None
    ) -> list[TaskResult]:
        results: list[TaskResult] = []
        for task in tasks:
            if target_time and task.time != target_time:
                continue
            task_schema = Task(
                id=task.id,
                user=task.user.username,
                time=task.time,
                action=task.action,
                target=task.target,
            )
            results.append(await self._run_single(task, task_schema))
        return results

    async def _run_single(self, task_model: TaskModel, task: Task) -> TaskResult:
        if not await self._user_service.can_execute(task.user):
            msg = f"User '{task.user}' has exceeded quota — skipping"
            logger.warning(msg)
            return TaskResult(task=task, success=False, message=msg)

        executor = get_executor(task.action)
        if executor is None:
            msg = f"No executor registered for action '{task.action}'"
            logger.error(msg)
            return TaskResult(task=task, success=False, message=msg)

        result = executor.execute(task.target, task.user)
        result.task = task

        if result.success:
            await self._user_service.record_execution(task.user)

        return result
