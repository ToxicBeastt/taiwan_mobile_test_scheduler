import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from executors import get_executor, EXECUTOR_REGISTRY
from executors.sync import SyncExecutor
from executors.backup import BackupExecutor
from executors.delete import DeleteExecutor


class TestExecutorRegistry:
    def test_registry_has_all_executors(self):
        assert "sync" in EXECUTOR_REGISTRY
        assert "backup" in EXECUTOR_REGISTRY
        assert "delete" in EXECUTOR_REGISTRY

    def test_get_executor_returns_correct_type(self):
        assert isinstance(get_executor("sync"), SyncExecutor)
        assert isinstance(get_executor("backup"), BackupExecutor)
        assert isinstance(get_executor("delete"), DeleteExecutor)

    def test_get_executor_unknown_returns_none(self):
        assert get_executor("nonexistent") is None


class TestSyncExecutor:
    def test_execute_success(self):
        executor = SyncExecutor()
        result = executor.execute("/data/x", "alice")
        assert result.success is True
        assert "Sync completed" in result.message
        assert result.task is None

    def test_action_name(self):
        assert SyncExecutor.action_name == "sync"


class TestBackupExecutor:
    def test_execute_success(self):
        executor = BackupExecutor()
        result = executor.execute("/srv/y", "bob")
        assert result.success is True
        assert "Backup completed" in result.message

    def test_action_name(self):
        assert BackupExecutor.action_name == "backup"


class TestDeleteExecutor:
    def test_execute_success(self):
        executor = DeleteExecutor()
        result = executor.execute("/tmp/z", "alice")
        assert result.success is True
        assert "Delete completed" in result.message

    def test_action_name(self):
        assert DeleteExecutor.action_name == "delete"
