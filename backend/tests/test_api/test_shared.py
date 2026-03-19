"""Tests for the share-link API endpoints."""

import secrets
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.models.message import MessageRole
from app.api.shared import _build_share_url, _to_share_response, _get_or_create_fork_project


def _make_session():
    s = MagicMock()
    s.id = uuid4()
    s.project_id = uuid4()
    s.name = "Test Session"
    s.description = None
    s.created_at = datetime.now(timezone.utc)
    s.updated_at = datetime.now(timezone.utc)
    return s


def _make_shared_experiment(session_id=None, expired=False, session=None):
    se = MagicMock()
    se.id = uuid4()
    se.session_id = session_id or uuid4()
    se.up_to_message_id = uuid4()
    se.share_token = secrets.token_hex(32)
    se.title = "Shared"
    se.description = None
    se.is_public = True
    se.view_count = 0
    if expired:
        se.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        se.is_expired = True
    else:
        se.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        se.is_expired = False
    se.created_at = datetime.now(timezone.utc)
    se.updated_at = datetime.now(timezone.utc)
    se.session = session
    return se


def _make_message(session_id=None, role=MessageRole.USER, content="hi"):
    m = MagicMock()
    m.id = uuid4()
    m.session_id = session_id or uuid4()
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
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    mock_db.delete = AsyncMock()
    mock_db.flush = AsyncMock()

    async def override():
        yield mock_db

    app.dependency_overrides[get_db] = override
    yield app, mock_db
    app.dependency_overrides.clear()


class TestHelpers:
    def test_build_share_url(self):
        request = MagicMock()
        request.headers = {"origin": "https://myapp.com"}
        url = _build_share_url(request, "abc123")
        assert url == "https://myapp.com/shared/abc123"

    def test_build_share_url_default(self):
        request = MagicMock()
        request.headers = {}
        url = _build_share_url(request, "abc123")
        assert url == "http://localhost:3000/shared/abc123"

    def test_to_share_response(self):
        se = _make_shared_experiment()
        request = MagicMock()
        request.headers = {"origin": "http://localhost:3000"}
        resp = _to_share_response(se, request)
        assert resp.share_token == se.share_token


class TestCreateShareLink:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(
                f"/api/sessions/{uuid4()}/share",
                json={"message_id": str(uuid4())},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_message_not_found(self, client_and_db):
        app, db = client_and_db
        session = _make_session()

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalar_one_or_none.return_value = None
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(
                f"/api/sessions/{session.id}/share",
                json={"message_id": str(uuid4())},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        message = _make_message(session.id)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalar_one_or_none.return_value = message
            return r

        db.execute = AsyncMock(side_effect=fake)

        now = datetime.now(timezone.utc)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.session_id = session.id
            obj.up_to_message_id = message.id
            obj.share_token = "abcdef1234567890"
            obj.title = "Shared"
            obj.description = None
            obj.is_public = True
            obj.view_count = 0
            obj.expires_at = now + timedelta(minutes=10)
            obj.created_at = now

        db.refresh = AsyncMock(side_effect=fake_refresh)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(
                f"/api/sessions/{session.id}/share",
                json={"message_id": str(message.id)},
            )
        assert resp.status_code == 201


class TestListSessionShares:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/shares")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalars.return_value.all.return_value = [se]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{session.id}/shares")
        assert resp.status_code == 200


class TestGetSharedContent:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/api/shared/nonexistent_token")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_expired(self, client_and_db):
        app, db = client_and_db
        se = _make_shared_experiment(expired=True)
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = se
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/shared/{se.share_token}")
        assert resp.status_code == 410

    @pytest.mark.asyncio
    async def test_target_message_missing(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id, session=session)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = se
            elif call_count[0] == 2:
                r.scalar_one_or_none.return_value = None
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/shared/{se.share_token}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id, session=session)
        msg = _make_message(session.id)
        target_msg = MagicMock()
        target_msg.id = se.up_to_message_id
        target_msg.created_at = datetime.now(timezone.utc)

        uf = MagicMock()
        uf.id = uuid4()
        uf.session_id = session.id
        uf.filename = "data.csv"
        uf.original_filename = "data.csv"
        uf.blob_url = "https://blob/data.csv"
        uf.file_size = 100
        uf.mime_type = "text/csv"
        uf.file_metadata = None
        uf.created_at = datetime.now(timezone.utc)
        uf.updated_at = datetime.now(timezone.utc)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = se
            elif call_count[0] == 2:
                r.scalar_one_or_none.return_value = target_msg
            elif call_count[0] == 3:
                r.scalars.return_value.all.return_value = [msg]
            elif call_count[0] == 4:
                r.scalars.return_value.all.return_value = [uf]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/shared/{se.share_token}")
        assert resp.status_code == 200


class TestForkSharedSession:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post("/api/shared/nonexistent/fork")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_expired(self, client_and_db):
        app, db = client_and_db
        se = _make_shared_experiment(expired=True)
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = se
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/shared/{se.share_token}/fork")
        assert resp.status_code == 410

    @pytest.mark.asyncio
    async def test_target_message_missing(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id, session=session)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = se
            elif call_count[0] == 2:
                r.scalar_one_or_none.return_value = None
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/shared/{se.share_token}/fork")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id, session=session)

        target_msg = MagicMock()
        target_msg.id = se.up_to_message_id
        target_msg.created_at = datetime.now(timezone.utc)

        src_msg = MagicMock()
        src_msg.id = uuid4()
        src_msg.role = MessageRole.USER
        src_msg.content = "hello"
        src_msg.code_execution = None

        src_file = MagicMock()
        src_file.id = uuid4()
        src_file.filename = "data.csv"
        src_file.original_filename = "data.csv"
        src_file.blob_url = "https://blob/data.csv"
        src_file.file_size = 100
        src_file.mime_type = "text/csv"
        src_file.file_metadata = None

        fork_project = MagicMock()
        fork_project.id = uuid4()

        new_session = MagicMock()
        new_session.id = uuid4()
        new_session.project_id = fork_project.id
        new_session.name = f"{session.name} (continued)"
        new_session.description = "Forked from shared link"
        new_session.created_at = datetime.now(timezone.utc)
        new_session.updated_at = datetime.now(timezone.utc)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = se
            elif call_count[0] == 2:
                r.scalar_one_or_none.return_value = target_msg
            elif call_count[0] == 3:
                r.scalar_one_or_none.return_value = fork_project
            elif call_count[0] == 4:
                r.scalars.return_value.all.return_value = [src_msg]
            elif call_count[0] == 5:
                r.scalars.return_value.all.return_value = [src_file]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async def fake_refresh(obj):
            obj.id = new_session.id
            obj.project_id = fork_project.id
            obj.name = new_session.name
            obj.description = new_session.description
            obj.created_at = new_session.created_at
            obj.updated_at = new_session.updated_at

        db.refresh = AsyncMock(side_effect=fake_refresh)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/shared/{se.share_token}/fork")
        assert resp.status_code == 201
        data = resp.json()
        assert data["message_count"] == 1
        assert data["file_count"] == 1

    @pytest.mark.asyncio
    async def test_fork_with_code_execution(self, client_and_db):
        app, db = client_and_db
        session = _make_session()
        se = _make_shared_experiment(session.id, session=session)

        target_msg = MagicMock()
        target_msg.id = se.up_to_message_id
        target_msg.created_at = datetime.now(timezone.utc)

        src_art = MagicMock()
        src_art.artifact_type = MagicMock()
        src_art.artifact_type.value = "plot_png"
        src_art.filename = "chart.png"
        src_art.blob_url = "https://blob/chart.png"
        src_art.file_size = 2048
        src_art.mime_type = "image/png"

        src_exec = MagicMock()
        src_exec.code = "print(1)"
        src_exec.status = MagicMock()
        src_exec.status.value = "success"
        src_exec.stdout = "1"
        src_exec.stderr = ""
        src_exec.error_message = None
        src_exec.execution_time_ms = 50
        src_exec.artifacts = [src_art]

        src_msg = MagicMock()
        src_msg.id = uuid4()
        src_msg.role = MessageRole.ASSISTANT
        src_msg.content = "Here's the result"
        src_msg.code_execution = src_exec

        fork_project = MagicMock()
        fork_project.id = uuid4()

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = se
            elif call_count[0] == 2:
                r.scalar_one_or_none.return_value = target_msg
            elif call_count[0] == 3:
                r.scalar_one_or_none.return_value = fork_project
            elif call_count[0] == 4:
                r.scalars.return_value.all.return_value = [src_msg]
            elif call_count[0] == 5:
                r.scalars.return_value.all.return_value = []
            return r

        db.execute = AsyncMock(side_effect=fake)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.project_id = fork_project.id
            obj.name = f"{session.name} (continued)"
            obj.description = "Forked from shared link"
            obj.created_at = datetime.now(timezone.utc)
            obj.updated_at = datetime.now(timezone.utc)

        db.refresh = AsyncMock(side_effect=fake_refresh)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(f"/api/shared/{se.share_token}/fork")
        assert resp.status_code == 201


class TestGetOrCreateForkProject:
    @pytest.mark.asyncio
    async def test_existing_project(self):
        db = AsyncMock()
        project = MagicMock()
        project.id = uuid4()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = project
        db.execute = AsyncMock(return_value=mock_r)

        result = await _get_or_create_fork_project(db)
        assert result is project

    @pytest.mark.asyncio
    async def test_create_new_project(self):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        await _get_or_create_fork_project(db)
        db.add.assert_called_once()


class TestDeleteShareLink:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.delete(f"/api/shared/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        se = _make_shared_experiment()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = se
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.delete(f"/api/shared/{se.id}")
        assert resp.status_code == 204
