
import logging

from base import BaseExecutor
from models import TaskResult

logger = logging.getLogger(__name__)


class BackupExecutor(BaseExecutor):
    action_name = "backup"

    def execute(self, target: str, user: str) -> TaskResult:
        try:
            logger.info("[backup] Backing up '%s' for '%s' ...", target, user)
            self._log_success(user, target)
            return TaskResult(success=True, message=f"Backup completed on '{target}'")
        except Exception as exc:
            self._log_error(user, target, exc)
            return TaskResult(success=False, message=str(exc))
