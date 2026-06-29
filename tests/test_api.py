import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest


class TestAPIUsers:
    @pytest.mark.asyncio
    async def test_list_users(self, client):
        resp = await client.get("/users/")
        assert resp.status_code == 200
        data = resp.json()
        usernames = {u["username"] for u in data}
        assert "alice" in usernames
        assert "bob" in usernames

    @pytest.mark.asyncio
    async def test_create_user(self, client):
        resp = await client.post("/users/", params={"username": "charlie", "quota": 10})
        assert resp.status_code == 201
        data = resp.json()
        assert data["quota"] == 10
        assert data["executed"] == 0

    @pytest.mark.asyncio
    async def test_create_duplicate_user(self, client):
        resp = await client.post("/users/", params={"username": "alice", "quota": 5})
        assert resp.status_code == 409


class TestAPITasks:
    @pytest.mark.asyncio
    async def test_add_task(self, client):
        resp = await client.post(
            "/tasks/add",
            json={"user": "alice", "time": "15:00", "action": "sync", "target": "/new"},
        )
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_add_task_unknown_user(self, client):
        resp = await client.post(
            "/tasks/add",
            json={"user": "ghost", "time": "15:00", "action": "sync", "target": "/x"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_run_tasks_now(self, client):
        await client.post(
            "/tasks/add",
            json={"user": "alice", "time": "12:00", "action": "sync", "target": "/a"},
        )
        await client.post(
            "/tasks/add",
            json={"user": "bob", "time": "12:00", "action": "backup", "target": "/b"},
        )
        resp = await client.post("/tasks/run")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert all(r["success"] for r in data)

    @pytest.mark.asyncio
    async def test_list_tasks(self, client):
        await client.post(
            "/tasks/add",
            json={"user": "alice", "time": "10:00", "action": "sync", "target": "/x"},
        )
        resp = await client.get("/tasks/")
        assert resp.status_code == 200


class TestAPIQuotas:
    @pytest.mark.asyncio
    async def test_reset_quotas(self, client):
        resp = await client.post("/quotas/reset")
        assert resp.status_code == 204


class TestSwaggerDocs:
    @pytest.mark.asyncio
    async def test_swagger_docs_available(self, client):
        resp = await client.get("/docs")
        assert resp.status_code == 200
        assert "swagger" in resp.text.lower()
