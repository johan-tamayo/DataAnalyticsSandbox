"""Tests for message API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.models.message import MessageRole


def _make_message(role=MessageRole.USER, content="hello"):
    m = MagicMock()
    m.id = uuid4()
    m.session_id = uuid4()
    m.role = role
    m.content = content
    m.code_execution = None
    m.created_at = datetime.now(timezone.utc)
    m.updated_at = datetime.now(timezone.utc)
    return m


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


class TestGetSessionMessages:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/messages")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        msg = _make_message()

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalars.return_value.all.return_value = [msg]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/messages")
        assert resp.status_code == 200
        assert len(resp.json()) == 1


class TestGetMessage:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/messages/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found(self, client_and_db):
        app, db = client_and_db
        msg = _make_message()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = msg
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/messages/{msg.id}")
        assert resp.status_code == 200
