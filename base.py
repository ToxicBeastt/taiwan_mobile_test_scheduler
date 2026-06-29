
import logging
from abc import ABC, abstractmethod

from models import TaskResult

logger = logging.getLogger(__name__)


class BaseExecutor(ABC):
    """Strategy interface for task executors."""

    @property
    @abstractmethod
    def action_name(self) -> str:
        """Unique action identifier (e.g. 'sync', 'backup')."""
        ...

    @abstractmethod
    def execute(self, target: str, user: str) -> TaskResult:
        """Run the action against *target* for *user* and return a result."""
        ...

    def _log_success(self, user: str, target: str) -> None:
        logger.info(
            "[%s] %s completed on '%s' for user '%s'",
            self.action_name,
            self.action_name.capitalize(),
            target,
            user,
        )

    def _log_error(self, user: str, target: str, error: Exception) -> None:
        logger.error(
            "[%s] Failed on '%s' for user '%s': %s",
            self.action_name,
            target,
            user,
            error,
        )
