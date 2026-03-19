"""Tests for version management API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


def _make_version(session_id=None):
    v = MagicMock()
    v.id = uuid4()
    v.session_id = session_id or uuid4()
    v.name = "v1"
    v.description = None
    v.snapshot_data = {"message_ids": [], "file_ids": [], "artifact_ids": [], "execution_ids": []}
    v.created_at = datetime.now(timezone.utc)
    v.updated_at = datetime.now(timezone.utc)
    return v


@pytest.fixture
def client_and_db():
    from app.main import app
    from app.db.database import get_db

    mock_db = AsyncMock()

    async def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    yield app, mock_db
    app.dependency_overrides.clear()


class TestCreateVersion:
    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        v = _make_version()
        with patch(
            "app.api.versions.VersioningService.create_snapshot",
            new_callable=AsyncMock,
            return_value=v,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.post(f"/api/sessions/{uuid4()}/versions", json={"name": "v1"})
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.create_snapshot",
            new_callable=AsyncMock,
            side_effect=ValueError("not found"),
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.post(f"/api/sessions/{uuid4()}/versions", json={"name": "v1"})
        assert resp.status_code == 404


class TestListVersions:
    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        versions = [_make_version()]
        with patch(
            "app.api.versions.VersioningService.list_versions",
            new_callable=AsyncMock,
            return_value=versions,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/sessions/{uuid4()}/versions")
        assert resp.status_code == 200
        assert len(resp.json()) == 1


class TestGetVersion:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.get_version",
            new_callable=AsyncMock,
            return_value=None,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found(self, client_and_db):
        app, db = client_and_db
        v = _make_version()
        with patch(
            "app.api.versions.VersioningService.get_version", new_callable=AsyncMock, return_value=v
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{v.id}")
        assert resp.status_code == 200


class TestGetVersionDetail:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.get_version_detail",
            new_callable=AsyncMock,
            return_value=None,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{uuid4()}/detail")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found(self, client_and_db):
        app, db = client_and_db
        v = _make_version()
        detail = {
            "version": v,
            "messages": [],
            "files": [],
            "artifacts": [],
            "executions": [],
        }
        with patch(
            "app.api.versions.VersioningService.get_version_detail",
            new_callable=AsyncMock,
            return_value=detail,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{v.id}/detail")
        assert resp.status_code == 200


class TestRestoreVersion:
    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        session.id = uuid4()
        with patch(
            "app.api.versions.VersioningService.restore_version",
            new_callable=AsyncMock,
            return_value=session,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.post(f"/api/versions/{uuid4()}/restore")
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.restore_version",
            new_callable=AsyncMock,
            side_effect=ValueError("not found"),
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.post(f"/api/versions/{uuid4()}/restore")
        assert resp.status_code == 404


class TestDeleteVersion:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.delete_version",
            new_callable=AsyncMock,
            return_value=False,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/versions/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.delete_version",
            new_callable=AsyncMock,
            return_value=True,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/versions/{uuid4()}")
        assert resp.status_code == 204


class TestCompareVersions:
    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        comparison = {"version_1": {}, "version_2": {}, "differences": {}}
        with patch(
            "app.api.versions.VersioningService.compare_versions",
            new_callable=AsyncMock,
            return_value=comparison,
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{uuid4()}/compare/{uuid4()}")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_error(self, client_and_db):
        app, db = client_and_db
        with patch(
            "app.api.versions.VersioningService.compare_versions",
            new_callable=AsyncMock,
            side_effect=ValueError("different sessions"),
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.get(f"/api/versions/{uuid4()}/compare/{uuid4()}")
        assert resp.status_code == 400
