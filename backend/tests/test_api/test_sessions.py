"""Tests for session API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


def _make_session(project_id=None):
    s = MagicMock()
    s.id = uuid4()
    s.project_id = project_id or uuid4()
    s.name = "Test Session"
    s.description = None
    s.created_at = datetime.now(timezone.utc)
    s.updated_at = datetime.now(timezone.utc)
    return s


def _make_project():
    p = MagicMock()
    p.id = uuid4()
    p.name = "Test Project"
    return p


@pytest.fixture
def client_and_db():
    from app.main import app
    from app.db.database import get_db

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    mock_db.delete = AsyncMock()

    async def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    yield app, mock_db
    app.dependency_overrides.clear()


class TestCreateSession:
    @pytest.mark.asyncio
    async def test_project_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/projects/{uuid4()}/sessions", json={"name": "Sess"})
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        project = _make_project()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = project
        db.execute = AsyncMock(return_value=mock_r)

        now = datetime.now(timezone.utc)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.project_id = project.id
            obj.name = "Sess"
            obj.description = None
            obj.created_at = now
            obj.updated_at = now

        db.refresh = AsyncMock(side_effect=fake_refresh)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/projects/{project.id}/sessions", json={"name": "Sess"})
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_name_too_short(self, client_and_db):
        app, db = client_and_db
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/projects/{uuid4()}/sessions", json={"name": ""})
        assert resp.status_code == 422


class TestListRecentSessions:
    @pytest.mark.asyncio
    async def test_empty(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.all.return_value = []
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/api/sessions/recent")
        assert resp.status_code == 200
        assert resp.json() == []

    @pytest.mark.asyncio
    async def test_with_sessions(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        mock_r = MagicMock()
        mock_r.all.return_value = [(session, "Project Name")]
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/api/sessions/recent")
        assert resp.status_code == 200
        assert len(resp.json()) == 1


class TestListProjectSessions:
    @pytest.mark.asyncio
    async def test_project_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/projects/{uuid4()}/sessions")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        project = _make_project()
        session = _make_session(project.id)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = project
            else:
                r.scalars.return_value.all.return_value = [session]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/projects/{project.id}/sessions")
        assert resp.status_code == 200


class TestGetSession:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found_with_counts(self, client_and_db):
        app, db = client_and_db
        session = _make_session()

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalar.return_value = 5
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{session.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["message_count"] == 5


class TestUpdateSession:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.put(f"/api/sessions/{uuid4()}", json={"name": "New Name"})
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        async def fake_refresh(obj):
            obj.name = "Updated"

        db.refresh = AsyncMock(side_effect=fake_refresh)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.put(
                f"/api/sessions/{session.id}",
                json={"name": "Updated", "description": "desc"},
            )
        assert resp.status_code == 200


class TestDeleteSession:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.delete(f"/api/sessions/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success_with_files(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        f = MagicMock()
        f.blob_url = "https://blob/file.csv"
        a = MagicMock()
        a.blob_url = "https://blob/artifact.png"
        session.uploaded_files = [f]
        session.artifacts = [a]
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.sessions.storage_service") as mock_storage:
            mock_storage.cleanup_old_files = AsyncMock(
                return_value={"deleted": [1, 2], "failed": []}
            )
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/sessions/{session.id}")
        assert resp.status_code == 204

    @pytest.mark.asyncio
    async def test_blob_cleanup_failure(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        f = MagicMock()
        f.blob_url = "https://blob/file.csv"
        session.uploaded_files = [f]
        session.artifacts = []
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.sessions.storage_service") as mock_storage:
            mock_storage.cleanup_old_files = AsyncMock(side_effect=Exception("boom"))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/sessions/{session.id}")
        assert resp.status_code == 204

    @pytest.mark.asyncio
    async def test_no_files(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        session.uploaded_files = []
        session.artifacts = []
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.delete(f"/api/sessions/{session.id}")
        assert resp.status_code == 204
