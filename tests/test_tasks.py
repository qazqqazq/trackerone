import pytest
from httpx import AsyncClient


async def _auth_headers(client: AsyncClient, email: str = "tasks@test.com") -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": email.split("@")[0], "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password123"},
    )
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_task_crud(client: AsyncClient):
    headers = await _auth_headers(client)

    created = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Write tests", "priority": "high"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    got = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
    assert got.status_code == 200
    assert got.json()["title"] == "Write tests"

    updated = await client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=headers,
        json={"status": "done"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"

    listing = await client.get("/api/v1/tasks?status=done", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1

    deleted = await client.delete(f"/api/v1/tasks/{task_id}", headers=headers)
    assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_tasks_require_auth(client: AsyncClient):
    resp = await client.get("/api/v1/tasks")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_search_filter(client: AsyncClient):
    headers = await _auth_headers(client, "search@test.com")
    await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "UniqueSearchTerm xyz", "description": "nothing"},
    )
    resp = await client.get("/api/v1/tasks?search=UniqueSearchTerm", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 1
