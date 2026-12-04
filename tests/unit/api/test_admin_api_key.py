"""Tests for the admin API key protection (app/api/security.py)."""

from httpx import AsyncClient
import pytest

from app.api.security import ADMIN_API_KEY_HEADER, requires_admin

API = "/api/v1"

PROJECT_PAYLOAD = {
    "title": "New Project",
    "description": "A long enough description for a project that needs at least some text to pass validation checks properly.",
    "start_date": "2024-01-01T00:00:00",
    "order_index": 0,
}

CONTACT_PAYLOAD = {
    "name": "Test User",
    "email": "test@example.com",
    "message": "This is a test message with enough characters to pass validation.",
}


# ---------------------------------------------------------------------------
# Pure rule: which requests need the admin key
# ---------------------------------------------------------------------------


class TestRequiresAdminRule:
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("GET", "/projects"),
            ("GET", "/cv"),
            ("GET", "/health"),
            ("HEAD", "/projects"),
            ("GET", "/languages"),
            ("POST", "/contact-messages"),
        ],
    )
    def test_public_requests(self, method, path):
        assert requires_admin(method, path) is False

    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("POST", "/projects"),
            ("PUT", "/projects/p-1"),
            ("PATCH", "/projects/reorder"),
            ("DELETE", "/projects/p-1"),
            ("post", "/languages"),
            ("GET", "/contact-messages"),
            ("GET", "/contact-messages/m-1"),
            ("GET", "/contact-messages/stats/summary"),
            ("DELETE", "/contact-messages/m-1"),
            ("POST", "/contact-messages/m-1"),
        ],
    )
    def test_protected_requests(self, method, path):
        assert requires_admin(method, path) is True

    def test_private_prefix_does_not_match_similar_paths(self):
        assert requires_admin("GET", "/contact-messages-archive") is False


# ---------------------------------------------------------------------------
# HTTP behaviour
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
class TestPublicAccess:
    async def test_public_get_without_key(self, anon_client: AsyncClient):
        response = await anon_client.get(f"{API}/projects")
        assert response.status_code == 200

    async def test_cv_without_key(self, anon_client: AsyncClient):
        response = await anon_client.get(f"{API}/cv")
        assert response.status_code == 200

    async def test_contact_form_without_key(self, anon_client: AsyncClient):
        response = await anon_client.post(
            f"{API}/contact-messages", json=CONTACT_PAYLOAD
        )
        assert response.status_code == 201


@pytest.mark.asyncio
class TestProtectedWithoutKey:
    async def test_create_without_key_returns_401(self, anon_client: AsyncClient):
        response = await anon_client.post(f"{API}/projects", json=PROJECT_PAYLOAD)
        assert response.status_code == 401
        assert response.json()["code"] == "UNAUTHORIZED"

    async def test_update_without_key_returns_401(self, anon_client: AsyncClient):
        response = await anon_client.put(
            f"{API}/projects/proj_001", json={"title": "Updated"}
        )
        assert response.status_code == 401

    async def test_delete_without_key_returns_401(self, anon_client: AsyncClient):
        response = await anon_client.delete(f"{API}/projects/proj_001")
        assert response.status_code == 401

    async def test_list_contact_messages_without_key_returns_401(
        self, anon_client: AsyncClient
    ):
        response = await anon_client.get(f"{API}/contact-messages")
        assert response.status_code == 401

    async def test_contact_stats_without_key_returns_401(
        self, anon_client: AsyncClient
    ):
        response = await anon_client.get(f"{API}/contact-messages/stats/summary")
        assert response.status_code == 401

    async def test_wrong_key_returns_401(self, anon_client: AsyncClient):
        response = await anon_client.post(
            f"{API}/projects",
            json=PROJECT_PAYLOAD,
            headers={ADMIN_API_KEY_HEADER: "wrong-key"},
        )
        assert response.status_code == 401

    async def test_empty_key_returns_401(self, anon_client: AsyncClient):
        response = await anon_client.post(
            f"{API}/projects",
            json=PROJECT_PAYLOAD,
            headers={ADMIN_API_KEY_HEADER: ""},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestProtectedWithKey:
    async def test_create_with_key(self, client: AsyncClient):
        response = await client.post(f"{API}/projects", json=PROJECT_PAYLOAD)
        assert response.status_code == 201

    async def test_list_contact_messages_with_key(self, client: AsyncClient):
        response = await client.get(f"{API}/contact-messages")
        assert response.status_code == 200


@pytest.mark.asyncio
class TestServerWithoutConfiguredKey:
    async def test_protected_route_fails_closed(
        self, client: AsyncClient, test_settings, monkeypatch
    ):
        monkeypatch.setattr(test_settings, "ADMIN_API_KEY", "")
        response = await client.post(f"{API}/projects", json=PROJECT_PAYLOAD)
        assert response.status_code == 401

    async def test_public_route_still_works(
        self, anon_client: AsyncClient, test_settings, monkeypatch
    ):
        monkeypatch.setattr(test_settings, "ADMIN_API_KEY", "")
        response = await anon_client.get(f"{API}/projects")
        assert response.status_code == 200
