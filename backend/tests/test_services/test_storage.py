"""Tests for StorageService (httpx-based Vercel Blob implementation)."""

import pytest
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.storage import StorageService, BlobError


@pytest.fixture
def storage():
    """Create a storage service with a test token."""
    with patch("app.services.storage.settings") as mock_settings:
        mock_settings.vercel_blob_token = "test-token"
        mock_settings.max_file_size_mb = 100
        service = StorageService()
    return service


@pytest.fixture
def storage_no_token():
    """Create a storage service without a token."""
    with patch("app.services.storage.settings") as mock_settings:
        mock_settings.vercel_blob_token = ""
        mock_settings.max_file_size_mb = 100
        service = StorageService()
    return service


def _mock_httpx_response(status_code=200, json_data=None, text="", headers=None):
    """Helper to build a mock httpx response."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = text
    resp.headers = headers or {}
    return resp


class TestStorageServiceInit:
    def test_initialization_with_token(self, storage):
        assert storage.token == "test-token"
        assert storage.api_url == "https://blob.vercel-storage.com"

    def test_initialization_without_token(self, storage_no_token):
        assert storage_no_token.token == ""


class TestUploadFile:
    @pytest.mark.asyncio
    async def test_success(self, storage):
        file_content = BytesIO(b"test content")
        mock_response = _mock_httpx_response(
            200, {"url": "https://blob.example.com/file.txt", "size": 12}
        )

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.upload_file(file_content, "file.txt", "text/plain", "folder")

        assert result["url"] == "https://blob.example.com/file.txt"
        assert result["pathname"] == "folder/file.txt"
        assert "uploaded_at" in result

    @pytest.mark.asyncio
    async def test_without_folder(self, storage):
        file_content = BytesIO(b"data")
        mock_response = _mock_httpx_response(200, {"url": "https://blob.example.com/file.txt"})

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.upload_file(file_content, "file.txt")

        assert result["pathname"] == "file.txt"

    @pytest.mark.asyncio
    async def test_no_token_raises(self, storage_no_token):
        file_content = BytesIO(b"data")
        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage_no_token.upload_file(file_content, "file.txt")

    @pytest.mark.asyncio
    async def test_http_error_raises(self, storage):
        file_content = BytesIO(b"data")
        mock_response = _mock_httpx_response(500, text="Internal Server Error")

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(BlobError, match="Upload failed"):
                await storage.upload_file(file_content, "file.txt")


class TestUploadFileFromBytes:
    @pytest.mark.asyncio
    async def test_success(self, storage):
        mock_response = _mock_httpx_response(
            201, {"url": "https://blob.example.com/data.bin", "size": 5}
        )

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.upload_file_from_bytes(
                b"bytes", "data.bin", "application/octet-stream", "uploads"
            )

        assert result["url"] == "https://blob.example.com/data.bin"
        assert result["pathname"] == "uploads/data.bin"

    @pytest.mark.asyncio
    async def test_no_token_raises(self, storage_no_token):
        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage_no_token.upload_file_from_bytes(b"data", "file.bin")


class TestDeleteFile:
    @pytest.mark.asyncio
    async def test_success(self, storage):
        mock_response = _mock_httpx_response(200)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.delete_file("https://blob.example.com/file.txt")

        assert result is True

    @pytest.mark.asyncio
    async def test_204_accepted(self, storage):
        mock_response = _mock_httpx_response(204)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.delete_file("https://blob.example.com/file.txt")

        assert result is True

    @pytest.mark.asyncio
    async def test_no_token_raises(self, storage_no_token):
        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage_no_token.delete_file("https://example.com/file.txt")

    @pytest.mark.asyncio
    async def test_http_error_raises(self, storage):
        mock_response = _mock_httpx_response(404, text="Not Found")

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(BlobError, match="Delete failed"):
                await storage.delete_file("https://blob.example.com/file.txt")


class TestGetFileMetadata:
    @pytest.mark.asyncio
    async def test_success(self, storage):
        mock_response = _mock_httpx_response(
            200,
            headers={
                "content-length": "1024",
                "content-type": "text/plain",
                "last-modified": "Fri, 20 Mar 2026 12:00:00 GMT",
            },
        )

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.head = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.get_file_metadata("https://blob.example.com/file.txt")

        assert result is not None
        assert result["url"] == "https://blob.example.com/file.txt"
        assert result["size"] == 1024
        assert result["content_type"] == "text/plain"

    @pytest.mark.asyncio
    async def test_not_found_returns_none(self, storage):
        mock_response = _mock_httpx_response(404)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.head = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.get_file_metadata("https://blob.example.com/missing.txt")

        assert result is None

    @pytest.mark.asyncio
    async def test_no_token_raises(self, storage_no_token):
        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage_no_token.get_file_metadata("https://example.com/file.txt")

    @pytest.mark.asyncio
    async def test_blob_error_returns_none(self, storage):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.head = AsyncMock(side_effect=BlobError("blob err"))

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.get_file_metadata("https://blob.example.com/file.txt")

        assert result is None

    @pytest.mark.asyncio
    async def test_exception_returns_none(self, storage):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.head = AsyncMock(side_effect=Exception("network error"))

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.get_file_metadata("https://blob.example.com/file.txt")

        assert result is None


class TestGenerateDownloadUrl:
    @pytest.mark.asyncio
    async def test_returns_same_url(self, storage):
        url = "https://blob.example.com/file.txt"
        result = await storage.generate_download_url(url)
        assert result == url


class TestCleanupOldFiles:
    @pytest.mark.asyncio
    async def test_all_succeed(self, storage):
        urls = ["https://blob.example.com/a.txt", "https://blob.example.com/b.txt"]

        mock_response = _mock_httpx_response(200)
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.cleanup_old_files(urls)

        assert len(result["deleted"]) == 2
        assert len(result["failed"]) == 0

    @pytest.mark.asyncio
    async def test_partial_failure(self, storage):
        urls = ["https://blob.example.com/a.txt", "https://blob.example.com/b.txt"]

        mock_ok = _mock_httpx_response(200)
        mock_fail = _mock_httpx_response(500, text="Server Error")

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(side_effect=[mock_ok, mock_fail])

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await storage.cleanup_old_files(urls)

        assert len(result["deleted"]) == 1
        assert len(result["failed"]) == 1

    @pytest.mark.asyncio
    async def test_empty_list(self, storage):
        result = await storage.cleanup_old_files([])
        assert result["deleted"] == []
        assert result["failed"] == []


class TestUploadFileFromBytesError:
    @pytest.mark.asyncio
    async def test_http_error(self, storage):
        mock_response = _mock_httpx_response(500, text="Error")

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(return_value=mock_response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(BlobError, match="Upload failed"):
                await storage.upload_file_from_bytes(b"data", "f.bin")

    @pytest.mark.asyncio
    async def test_unexpected_error(self, storage):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(side_effect=RuntimeError("network"))

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(RuntimeError):
                await storage.upload_file_from_bytes(b"data", "f.bin")


class TestUploadFileUnexpectedError:
    @pytest.mark.asyncio
    async def test_unexpected_error(self, storage):
        from io import BytesIO

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.put = AsyncMock(side_effect=RuntimeError("timeout"))

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(RuntimeError):
                await storage.upload_file(BytesIO(b"data"), "f.txt")


class TestDeleteFileUnexpectedError:
    @pytest.mark.asyncio
    async def test_unexpected_error(self, storage):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.delete = AsyncMock(side_effect=RuntimeError("network"))

        with patch("httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(RuntimeError):
                await storage.delete_file("https://blob.example.com/f.txt")


class TestFileSizeHelpers:
    def test_get_file_size_mb(self, storage):
        assert storage.get_file_size_mb(1024 * 1024) == 1.0
        assert storage.get_file_size_mb(5 * 1024 * 1024) == 5.0
        assert storage.get_file_size_mb(0) == 0.0

    def test_validate_file_size_within_limit(self, storage):
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100
            assert storage.validate_file_size(50 * 1024 * 1024) is True

    def test_validate_file_size_at_limit(self, storage):
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100
            assert storage.validate_file_size(100 * 1024 * 1024) is True

    def test_validate_file_size_exceeds_limit(self, storage):
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100
            assert storage.validate_file_size(150 * 1024 * 1024) is False
