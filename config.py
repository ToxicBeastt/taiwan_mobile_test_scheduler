import os

SCHEDULER_CHECK_INTERVAL_SECONDS: int = int(
    os.getenv("SCHEDULER_INTERVAL", "60")
)

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://scheduler:scheduler@localhost:5432/scheduler",
)

DATABASE_URL_SYNC: str = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql+psycopg2://scheduler:scheduler@localhost:5432/scheduler",
)

SEED_DATA: bool = os.getenv("SEED_DATA", "true").lower() == "true"
