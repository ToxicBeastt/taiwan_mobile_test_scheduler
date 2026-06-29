import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator, List

import asyncio
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from config import LOG_LEVEL, SCHEDULER_CHECK_INTERVAL_SECONDS, SEED_DATA
from database import get_async_session, init_db
from db_models import TaskModel
from models import TaskCreate, TaskResult, UserQuota
from services.task_runner import TaskRunner, TaskService
from services.user_service import UserService

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def _scheduler_loop() -> None:
    logger.info(
        "Scheduler started (check interval: %ds)",
        SCHEDULER_CHECK_INTERVAL_SECONDS,
    )
    while True:
        now = datetime.now().strftime("%H:%M")
        async for session in get_async_session():
            user_service = UserService(session)
            task_service = TaskService(session)
            runner = TaskRunner(user_service)
            tasks = await task_service.list_tasks()
            results = await runner.run_tasks(tasks, target_time=now)
            for r in results:
                level = logging.INFO if r.success else logging.WARNING
                logger.log(level, "Task result: %s", r.message)
        await asyncio.sleep(SCHEDULER_CHECK_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    logger.info("Database tables created")

    if SEED_DATA:
        async for session in get_async_session():
            user_service = UserService(session)
            await user_service.seed_default_users()
            break

    task = asyncio.create_task(_scheduler_loop())
    yield
    task.cancel()


app = FastAPI(
    title="Task Scheduler",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/users/", response_model=list[UserQuota])
async def list_users(session: AsyncSession = Depends(get_async_session)):
    service = UserService(session)
    users = await service.list_users()
    return [
        UserQuota(id=u.id, username=u.username, quota=u.quota, executed=u.executed)
        for u in users
    ]


@app.post("/users/", response_model=UserQuota, status_code=201)
async def create_user(
    username: str,
    quota: int,
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    try:
        user = await service.add_user(username, quota)
        return UserQuota(
            id=user.id, username=user.username, quota=user.quota, executed=user.executed
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.get("/tasks/", response_model=list[TaskResult])
async def list_tasks(session: AsyncSession = Depends(get_async_session)):
    task_service = TaskService(session)
    tasks = await task_service.list_tasks()
    return [
        TaskResult(
            task=TaskCreate(
                user=t.user.username, time=t.time, action=t.action, target=t.target
            ),
            success=True,
            message="Scheduled task",
        )
        for t in tasks
    ]


@app.post("/tasks/add", status_code=201)
async def add_task(
    data: TaskCreate,
    session: AsyncSession = Depends(get_async_session),
):
    service = TaskService(session)
    try:
        task = await service.add_task(data)
        return {"id": task.id, "message": "Task created"}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/tasks/run", response_model=list[TaskResult])
async def run_tasks_now(session: AsyncSession = Depends(get_async_session)):
    user_service = UserService(session)
    task_service = TaskService(session)
    runner = TaskRunner(user_service)
    tasks = await task_service.list_tasks()
    return await runner.run_tasks(tasks, target_time=None)


@app.post("/quotas/reset", status_code=204)
async def reset_quotas(session: AsyncSession = Depends(get_async_session)):
    service = UserService(session)
    await service.reset_all_quotas()
