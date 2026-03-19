"""Tests for artifact API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.models.artifact import ArtifactType


def _make_artifact():
    a = MagicMock()
    a.id = uuid4()
    a.session_id = uuid4()
    a.code_execution_id = uuid4()
    a.artifact_type = ArtifactType.PLOT_PNG
    a.filename = "chart.png"
    a.blob_url = "https://blob.example.com/chart.png"
    a.file_size = 2048
    a.mime_type = "image/png"
    a.created_at = datetime.now(timezone.utc)
    a.updated_at = datetime.now(timezone.utc)
    return a


@pytest.fixture
def client_and_db():
    from app.main import app
    from app.db.database import get_db

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock()

    async def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    yield app, mock_db
    app.dependency_overrides.clear()


class TestGetSessionArtifacts:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/artifacts")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        sid = uuid4()
        session = MagicMock()
        session.id = sid
        art = _make_artifact()

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalars.return_value.all.return_value = [art]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{sid}/artifacts")
        assert resp.status_code == 200
        assert len(resp.json()) == 1


class TestGetArtifact:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/artifacts/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found(self, client_and_db):
        app, db = client_and_db
        art = _make_artifact()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = art
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/artifacts/{art.id}")
        assert resp.status_code == 200


class TestDownloadArtifact:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test", follow_redirects=False
        ) as c:
            resp = await c.get(f"/api/artifacts/{uuid4()}/download")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_redirect(self, client_and_db):
        app, db = client_and_db
        art = _make_artifact()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = art
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test", follow_redirects=False
        ) as c:
            resp = await c.get(f"/api/artifacts/{art.id}/download")
        assert resp.status_code == 307
        assert resp.headers["location"] == art.blob_url
