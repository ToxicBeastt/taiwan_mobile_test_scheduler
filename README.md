# Task Scheduler API

Modular task scheduling application built with FastAPI, SQLAlchemy 2.0, and PostgreSQL. Implements Clean Architecture and the Strategy Design Pattern.

## Architecture

```
schedule/
├── main.py                 # FastAPI app, scheduler loop, endpoints
├── models.py               # Pydantic schemas (UserQuota, Task, TaskResult)
├── db_models.py            # SQLAlchemy ORM models (UserModel, TaskModel)
├── database.py             # Engine, session factory, Base
├── base.py                 # BaseExecutor ABC (Strategy interface)
├── config.py               # Environment-driven configuration
├── Dockerfile              # App container
├── docker-compose.yml      # App + PostgreSQL
├── requirements.txt        # Python dependencies
├── pyproject.toml           # Pytest configuration
├── executors/
│   ├── __init__.py         # Executor registry (action_name -> instance)
│   ├── sync.py             # SyncExecutor
│   ├── backup.py           # BackupExecutor
│   └── delete.py           # DeleteExecutor
├── services/
│   ├── user_service.py     # User & quota management (DB-backed)
│   └── task_runner.py      # TaskService CRUD + TaskRunner orchestration
└── tests/
    ├── conftest.py          # Test fixtures (SQLite in-memory DB)
    ├── test_user_service.py
    ├── test_executors.py
    ├── test_task_runner.py
    └── test_api.py
```

## How It Works

1. **Users** are stored in PostgreSQL with a daily task quota (e.g., alice = 3 tasks/day).
2. **Tasks** are persisted in the `tasks` table with `HH:MM` schedule, `action`, and `target`.
3. A **background scheduler** runs every 60 seconds, queries tasks from DB, checks if current time matches, then executes.
4. Each task goes through the **Strategy Pattern**: `TaskRunner` looks up the correct executor (`sync`, `backup`, `delete`) from a registry and delegates execution.
5. If a user exceeds their quota, the task is skipped with a warning log.
6. Default users (`alice`, `bob`) are seeded on first startup via `SEED_DATA=true`.

### Adding a New Action

1. Create a new file in `executors/`, e.g. `executors/notify.py`:

```python
from base import BaseExecutor
from models import TaskResult

class NotifyExecutor(BaseExecutor):
    action_name = "notify"

    def execute(self, target: str, user: str) -> TaskResult:
        # your logic here
        self._log_success(user, target)
        return TaskResult(success=True, message=f"Notification sent to '{target}'")
```

2. Register it in `executors/__init__.py`:

```python
from executors.notify import NotifyExecutor

_EXECUTOR_CLASSES = [
    SyncExecutor,
    BackupExecutor,
    DeleteExecutor,
    NotifyExecutor,  # add this
]
```

Done. The new action is now available in tasks.

## Prerequisites

- Docker & Docker Compose (recommended)
- OR Python 3.10+ with PostgreSQL installed locally

## Quick Start with Docker (Recommended)

```bash
cd schedule

# Start PostgreSQL + App
docker compose up --build -d

# Check status
docker compose ps

# View logs
docker compose logs -f app

# Stop
docker compose down
```

The app starts at **http://localhost:8000**. Swagger UI at **http://localhost:8000/docs**.

## Manual Installation (Without Docker)

```bash
cd schedule

# Install dependencies
pip install -r requirements.txt

# Make sure PostgreSQL is running, then set env vars:
export DATABASE_URL="postgresql+asyncpg://scheduler:scheduler@localhost:5432/scheduler"
export DATABASE_URL_SYNC="postgresql+psycopg2://scheduler:scheduler@localhost:5432/scheduler"

# Create the database (via psql or any DB client)
# CREATE DATABASE scheduler;
# CREATE USER scheduler WITH PASSWORD 'scheduler';
# GRANT ALL PRIVILEGES ON DATABASE scheduler TO scheduler;

# Run the application
uvicorn main:app --reload
```

## API Endpoints

| Method | Endpoint         | Description                          |
|--------|------------------|--------------------------------------|
| GET    | `/users/`        | List all users and their quota status|
| POST   | `/users/`        | Create a new user (`username`, `quota` as query params) |
| GET    | `/tasks/`        | List all scheduled tasks             |
| POST   | `/tasks/add`     | Add a new scheduled task (JSON body) |
| POST   | `/tasks/run`     | Execute all tasks immediately        |
| POST   | `/quotas/reset`  | Reset all execution counters to zero |

### Example: Add a Task

```bash
curl -X POST http://localhost:8000/tasks/add \
  -H "Content-Type: application/json" \
  -d '{"user": "alice", "time": "14:30", "action": "sync", "target": "/data/new"}'
```

### Example: Run All Tasks Now

```bash
curl -X POST http://localhost:8000/tasks/run
```

## Swagger / OpenAPI Docs

FastAPI auto-generates interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Running Tests

Tests use an in-memory SQLite database (no PostgreSQL needed):

```bash
python -m pytest -v
```

Expected output: **34 tests passed** covering user service, executors, task runner, and all API endpoints.

## Configuration

| Variable               | Default                                              | Description                    |
|------------------------|------------------------------------------------------|--------------------------------|
| `DATABASE_URL`         | `postgresql+asyncpg://scheduler:scheduler@localhost:5432/scheduler` | Async DB connection string |
| `DATABASE_URL_SYNC`    | `postgresql+psycopg2://scheduler:scheduler@localhost:5432/scheduler` | Sync DB connection string  |
| `SCHEDULER_INTERVAL`   | `60`                                                 | Scheduler check interval (sec) |
| `LOG_LEVEL`            | `INFO`                                               | Python logging level           |
| `SEED_DATA`            | `true`                                               | Seed default users on startup  |

```bash
# Example: check every 30 seconds with debug logging
SCHEDULER_INTERVAL=30 LOG_LEVEL=DEBUG uvicorn main:app --reload
```
