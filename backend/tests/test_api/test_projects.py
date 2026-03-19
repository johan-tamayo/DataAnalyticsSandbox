"""Tests for the project CRUD API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.models.project import Project


def _make_project(name="Test Project", description="desc"):
    """Create a mock Project ORM object."""
    proj = MagicMock(spec=Project)
    proj.id = uuid4()
    proj.name = name
    proj.description = description
    proj.created_at = datetime.now(timezone.utc)
    proj.updated_at = datetime.now(timezone.utc)
    return proj


@pytest.fixture
def mock_db():
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.delete = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def client_and_db(mock_db):
    from app.main import app
    from app.db.database import get_db

    async def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    yield app, mock_db
    app.dependency_overrides.clear()


class TestCreateProject:
    @pytest.mark.asyncio
    async def test_create_success(self, client_and_db):
        app, db = client_and_db
        proj = _make_project()

        async def fake_refresh(obj):
            obj.id = proj.id
            obj.name = "New Project"
            obj.description = "A new one"
            obj.created_at = proj.created_at
            obj.updated_at = proj.updated_at

        db.refresh = AsyncMock(side_effect=fake_refresh)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/projects",
                json={"name": "New Project", "description": "A new one"},
            )

        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "New Project"

    @pytest.mark.asyncio
    async def test_create_name_required(self, client_and_db):
        app, _db = client_and_db
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/projects", json={"description": "no name"})

        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_empty_name(self, client_and_db):
        app, _db = client_and_db
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/projects", json={"name": ""})

        assert resp.status_code == 422


class TestListProjects:
    @pytest.mark.asyncio
    async def test_list_empty(self, client_and_db):
        app, db = client_and_db
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/projects")

        assert resp.status_code == 200
        assert resp.json() == []

    @pytest.mark.asyncio
    async def test_list_with_projects(self, client_and_db):
        app, db = client_and_db
        projects = [_make_project("Proj A"), _make_project("Proj B")]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = projects
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/projects")

        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2


class TestGetProject:
    @pytest.mark.asyncio
    async def test_get_existing(self, client_and_db):
        app, db = client_and_db
        proj = _make_project()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = proj
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/projects/{proj.id}")

        assert resp.status_code == 200
        assert resp.json()["name"] == "Test Project"

    @pytest.mark.asyncio
    async def test_get_not_found(self, client_and_db):
        app, db = client_and_db

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/projects/{uuid4()}")

        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_get_invalid_uuid(self, client_and_db):
        app, _db = client_and_db
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/projects/not-a-uuid")

        assert resp.status_code == 422


class TestUpdateProject:
    @pytest.mark.asyncio
    async def test_update_success(self, client_and_db):
        app, db = client_and_db
        proj = _make_project()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = proj
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                f"/api/projects/{proj.id}",
                json={"name": "Updated Name"},
            )

        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_update_with_description(self, client_and_db):
        app, db = client_and_db
        proj = _make_project()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = proj
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                f"/api/projects/{proj.id}",
                json={"name": "Updated", "description": "New desc"},
            )

        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_update_not_found(self, client_and_db):
        app, db = client_and_db

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.put(
                f"/api/projects/{uuid4()}",
                json={"name": "new"},
            )

        assert resp.status_code == 404


class TestDeleteProject:
    @pytest.mark.asyncio
    async def test_delete_success(self, client_and_db):
        app, db = client_and_db
        proj = _make_project()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = proj
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.delete(f"/api/projects/{proj.id}")

        assert resp.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_not_found(self, client_and_db):
        app, db = client_and_db

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.delete(f"/api/projects/{uuid4()}")

        assert resp.status_code == 404
