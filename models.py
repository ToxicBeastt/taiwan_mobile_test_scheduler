from pydantic import BaseModel, Field


class UserQuota(BaseModel):
    id: int | None = None
    username: str
    quota: int = Field(..., ge=1, description="Max tasks per day")
    executed: int = Field(default=0, ge=0, description="Tasks executed today")

    model_config = {"from_attributes": True}


class Task(BaseModel):
    id: int | None = None
    user: str
    time: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="HH:MM")
    action: str
    target: str

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    user: str
    time: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="HH:MM")
    action: str
    target: str


class TaskResult(BaseModel):
    task: Task | None = None
    success: bool
    message: str
