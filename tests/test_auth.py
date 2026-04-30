import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "user@test.com", "username": "usertest", "password": "password123"},
    )
    assert reg.status_code == 201
    assert reg.json()["email"] == "user@test.com"

    dup = await client.post(
        "/api/v1/auth/register",
        json={"email": "user@test.com", "username": "other", "password": "password123"},
    )
    assert dup.status_code == 400

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@test.com", "password": "password123"},
    )
    assert login.status_code == 200
    data = login.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_refresh_and_logout(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@test.com", "username": "refreshuser", "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "refresh@test.com", "password": "password123"},
    )
    refresh_token = login.json()["refresh_token"]

    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]

    logout = await client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert logout.status_code == 204

    again = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_refresh},
    )
    assert again.status_code == 401
