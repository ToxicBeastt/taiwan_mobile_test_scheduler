
from typing import Dict, Type

from base import BaseExecutor
from executors.backup import BackupExecutor
from executors.delete import DeleteExecutor
from executors.sync import SyncExecutor

# Registry: action_name -> executor class
_EXECUTOR_CLASSES: list[Type[BaseExecutor]] = [
    SyncExecutor,
    BackupExecutor,
    DeleteExecutor,
]

EXECUTOR_REGISTRY: Dict[str, BaseExecutor] = {
    cls.action_name: cls() for cls in _EXECUTOR_CLASSES
}


def get_executor(action: str) -> BaseExecutor | None:
    return EXECUTOR_REGISTRY.get(action)
