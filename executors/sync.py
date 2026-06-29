
import logging

from base import BaseExecutor
from models import TaskResult

logger = logging.getLogger(__name__)


class SyncExecutor(BaseExecutor):
    action_name = "sync"

    def execute(self, target: str, user: str) -> TaskResult:
        try:
            logger.info("[sync] Syncing data at '%s' for '%s' ...", target, user)
            self._log_success(user, target)
            return TaskResult(success=True, message=f"Sync completed on '{target}'")
        except Exception as exc:
            self._log_error(user, target, exc)
            return TaskResult(success=False, message=str(exc))
