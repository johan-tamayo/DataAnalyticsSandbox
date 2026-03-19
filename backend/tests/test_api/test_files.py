"""Tests for file upload & management API endpoints."""

from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.files import _validate_file_type, _get_mime_type


class TestValidateFileType:
    def test_csv(self):
        assert _validate_file_type("data.csv") is True

    def test_tsv(self):
        assert _validate_file_type("data.tsv") is True

    def test_xlsx(self):
        assert _validate_file_type("data.xlsx") is True

    def test_xls(self):
        assert _validate_file_type("data.xls") is True

    def test_case_insensitive(self):
        assert _validate_file_type("DATA.CSV") is True

    def test_unsupported(self):
        assert _validate_file_type("data.json") is False

    def test_empty(self):
        assert _validate_file_type("") is False


class TestGetMimeType:
    def test_csv(self):
        assert _get_mime_type("data.csv") == "text/csv"

    def test_tsv(self):
        assert _get_mime_type("data.tsv") == "text/tab-separated-values"

    def test_xlsx(self):
        assert (
            _get_mime_type("data.xlsx")
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    def test_unknown(self):
        assert _get_mime_type("data.bin") == "application/octet-stream"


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


class TestUploadFile:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(
                f"/api/sessions/{uuid4()}/files",
                files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_invalid_file_type(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.post(
                f"/api/sessions/{uuid4()}/files",
                files={"file": ("data.json", b"{}", "application/json")},
            )
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_file_too_large(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.validate_file_size.return_value = False
            with patch("app.api.files.settings") as mock_settings:
                mock_settings.max_file_size_mb = 1

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as c:
                    resp = await c.post(
                        f"/api/sessions/{uuid4()}/files",
                        files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
                    )
        assert resp.status_code == 413

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        now = datetime.now(timezone.utc)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.filename = "test.csv"
            obj.original_filename = "data.csv"
            obj.file_size = 10
            obj.mime_type = "text/csv"
            obj.blob_url = "https://blob/test.csv"
            obj.created_at = now
            obj.updated_at = now
            obj.session_id = uuid4()
            obj.file_metadata = None

        db.refresh = AsyncMock(side_effect=fake_refresh)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.validate_file_size.return_value = True
            mock_storage.upload_file_from_bytes = AsyncMock(
                return_value={"url": "https://blob/test.csv", "size": 10}
            )
            with patch("app.api.files.extract_file_schema", return_value={"row_count": 1}):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as c:
                    resp = await c.post(
                        f"/api/sessions/{uuid4()}/files",
                        files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
                    )
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_upload_exception(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.validate_file_size.return_value = True
            mock_storage.upload_file_from_bytes = AsyncMock(side_effect=Exception("upload failed"))

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.post(
                    f"/api/sessions/{uuid4()}/files",
                    files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
                )
        assert resp.status_code == 500


class TestListSessionFiles:
    @pytest.mark.asyncio
    async def test_session_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/files")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        f = MagicMock()
        f.id = uuid4()
        f.session_id = uuid4()
        f.filename = "data.csv"
        f.original_filename = "data.csv"
        f.blob_url = "https://blob/data.csv"
        f.file_size = 100
        f.mime_type = "text/csv"
        f.file_metadata = None
        f.created_at = datetime.now(timezone.utc)
        f.updated_at = datetime.now(timezone.utc)

        call_count = [0]

        def fake(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            else:
                r.scalars.return_value.all.return_value = [f]
            return r

        db.execute = AsyncMock(side_effect=fake)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/sessions/{uuid4()}/files")
        assert resp.status_code == 200


class TestUploadFileMetadataErrors:
    @pytest.mark.asyncio
    async def test_file_parsing_exception(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        now = datetime.now(timezone.utc)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.filename = "test.csv"
            obj.original_filename = "data.csv"
            obj.file_size = 10
            obj.mime_type = "text/csv"
            obj.blob_url = "https://blob/test.csv"
            obj.created_at = now
            obj.updated_at = now
            obj.session_id = uuid4()
            obj.file_metadata = None

        db.refresh = AsyncMock(side_effect=fake_refresh)

        from app.utils.exceptions import FileParsingException

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.validate_file_size.return_value = True
            mock_storage.upload_file_from_bytes = AsyncMock(
                return_value={"url": "https://blob/test.csv", "size": 10}
            )
            with patch(
                "app.api.files.extract_file_schema", side_effect=FileParsingException("bad")
            ):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as c:
                    resp = await c.post(
                        f"/api/sessions/{uuid4()}/files",
                        files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
                    )
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_unexpected_metadata_exception(self, client_and_db):
        app, db = client_and_db
        session = MagicMock()
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_r)

        now = datetime.now(timezone.utc)

        async def fake_refresh(obj):
            obj.id = uuid4()
            obj.filename = "test.csv"
            obj.original_filename = "data.csv"
            obj.file_size = 10
            obj.mime_type = "text/csv"
            obj.blob_url = "https://blob/test.csv"
            obj.created_at = now
            obj.updated_at = now
            obj.session_id = uuid4()
            obj.file_metadata = None

        db.refresh = AsyncMock(side_effect=fake_refresh)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.validate_file_size.return_value = True
            mock_storage.upload_file_from_bytes = AsyncMock(
                return_value={"url": "https://blob/test.csv", "size": 10}
            )
            with patch("app.api.files.extract_file_schema", side_effect=RuntimeError("weird")):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as c:
                    resp = await c.post(
                        f"/api/sessions/{uuid4()}/files",
                        files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
                    )
        assert resp.status_code == 201


class TestGetFile:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/files/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_found(self, client_and_db):
        app, db = client_and_db
        f = MagicMock()
        f.id = uuid4()
        f.session_id = uuid4()
        f.filename = "data.csv"
        f.original_filename = "data.csv"
        f.blob_url = "https://blob/data.csv"
        f.file_size = 100
        f.mime_type = "text/csv"
        f.file_metadata = None
        f.created_at = datetime.now(timezone.utc)
        f.updated_at = datetime.now(timezone.utc)
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = f
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get(f"/api/files/{f.id}")
        assert resp.status_code == 200


class TestDeleteFile:
    @pytest.mark.asyncio
    async def test_not_found(self, client_and_db):
        app, db = client_and_db
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_r)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.delete(f"/api/files/{uuid4()}")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_success(self, client_and_db):
        app, db = client_and_db
        f = MagicMock()
        f.blob_url = "https://blob/data.csv"
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = f
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.delete_file = AsyncMock()
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/files/{uuid4()}")
        assert resp.status_code == 204

    @pytest.mark.asyncio
    async def test_blob_delete_error_continues(self, client_and_db):
        app, db = client_and_db
        f = MagicMock()
        f.blob_url = "https://blob/data.csv"
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = f
        db.execute = AsyncMock(return_value=mock_r)

        with patch("app.api.files.storage_service") as mock_storage:
            mock_storage.delete_file = AsyncMock(side_effect=Exception("blob error"))
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
                resp = await c.delete(f"/api/files/{uuid4()}")
        assert resp.status_code == 204
