"""Tests for Vercel Blob storage service"""

import pytest
from io import BytesIO
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.services.storage import StorageService, storage_service
from vercel_blob import BlobRequestError


@pytest.fixture
def storage():
    """Create a storage service instance for testing"""
    service = StorageService()
    service.token = "test-token"
    return service


@pytest.fixture
def mock_blob_response():
    """Mock blob response object"""
    blob = Mock()
    blob.url = "https://blob.vercel-storage.com/test-file.txt"
    blob.pathname = "test-folder/test-file.txt"
    blob.size = 1024
    return blob


@pytest.fixture
def mock_head_response():
    """Mock head response object"""
    metadata = Mock()
    metadata.url = "https://blob.vercel-storage.com/test-file.txt"
    metadata.size = 1024
    metadata.uploadedAt = "2024-03-15T12:00:00Z"
    metadata.contentType = "text/plain"
    return metadata


class TestStorageService:
    """Test cases for StorageService"""

    def test_initialization(self):
        """Test service initializes correctly"""
        service = StorageService()
        assert service.token is not None or service.token == ""

    def test_initialization_without_token(self):
        """Test initialization warning when token is not set"""
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.vercel_blob_token = ""
            service = StorageService()
            assert service.token == ""

    @pytest.mark.asyncio
    async def test_upload_file_success(self, storage, mock_blob_response):
        """Test successful file upload"""
        file_content = BytesIO(b"test content")
        filename = "test-file.txt"

        with patch("app.services.storage.put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = mock_blob_response

            result = await storage.upload_file(
                file_content=file_content,
                filename=filename,
                content_type="text/plain",
                folder="test-folder",
            )

            assert result["url"] == mock_blob_response.url
            assert result["pathname"] == mock_blob_response.pathname
            assert result["size"] == mock_blob_response.size
            assert "uploaded_at" in result

            mock_put.assert_called_once()
            call_args = mock_put.call_args
            assert call_args[1]["pathname"] == "test-folder/test-file.txt"
            assert call_args[1]["body"] == b"test content"
            assert call_args[1]["options"]["access"] == "public"
            assert call_args[1]["options"]["token"] == "test-token"
            assert call_args[1]["options"]["contentType"] == "text/plain"

    @pytest.mark.asyncio
    async def test_upload_file_without_folder(self, storage, mock_blob_response):
        """Test file upload without folder parameter"""
        file_content = BytesIO(b"test content")
        filename = "test-file.txt"

        with patch("app.services.storage.put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = mock_blob_response

            result = await storage.upload_file(
                file_content=file_content,
                filename=filename,
            )

            assert result["url"] == mock_blob_response.url
            call_args = mock_put.call_args
            assert call_args[1]["pathname"] == "test-file.txt"

    @pytest.mark.asyncio
    async def test_upload_file_no_token(self):
        """Test upload fails without token"""
        storage = StorageService()
        storage.token = ""

        file_content = BytesIO(b"test content")

        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage.upload_file(file_content, "test.txt")

    @pytest.mark.asyncio
    async def test_upload_file_blob_error(self, storage):
        """Test upload handles BlobError"""
        file_content = BytesIO(b"test content")

        with patch("app.services.storage.put", new_callable=AsyncMock) as mock_put:
            mock_put.side_effect = BlobRequestError("Upload failed")

            with pytest.raises((BlobRequestError, Exception)):
                await storage.upload_file(file_content, "test.txt")

    @pytest.mark.asyncio
    async def test_upload_file_from_bytes_success(self, storage, mock_blob_response):
        """Test successful file upload from bytes"""
        file_bytes = b"test content bytes"
        filename = "test-file.txt"

        with patch("app.services.storage.put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = mock_blob_response

            result = await storage.upload_file_from_bytes(
                file_bytes=file_bytes,
                filename=filename,
                content_type="text/plain",
                folder="test-folder",
            )

            assert result["url"] == mock_blob_response.url
            assert result["pathname"] == mock_blob_response.pathname
            assert result["size"] == mock_blob_response.size

            mock_put.assert_called_once()
            call_args = mock_put.call_args
            assert call_args[1]["pathname"] == "test-folder/test-file.txt"
            assert call_args[1]["body"] == file_bytes

    @pytest.mark.asyncio
    async def test_upload_file_from_bytes_no_token(self):
        """Test upload from bytes fails without token"""
        storage = StorageService()
        storage.token = ""

        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage.upload_file_from_bytes(b"test", "test.txt")

    @pytest.mark.asyncio
    async def test_delete_file_success(self, storage):
        """Test successful file deletion"""
        url = "https://blob.vercel-storage.com/test-file.txt"

        with patch("app.services.storage.delete", new_callable=AsyncMock) as mock_delete:
            result = await storage.delete_file(url)

            assert result is True
            mock_delete.assert_called_once_with(
                url, options={"token": "test-token"}
            )

    @pytest.mark.asyncio
    async def test_delete_file_no_token(self):
        """Test delete fails without token"""
        storage = StorageService()
        storage.token = ""

        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage.delete_file("https://example.com/file.txt")

    @pytest.mark.asyncio
    async def test_delete_file_blob_error(self, storage):
        """Test delete handles BlobError"""
        url = "https://blob.vercel-storage.com/test-file.txt"

        with patch("app.services.storage.delete", new_callable=AsyncMock) as mock_delete:
            mock_delete.side_effect = BlobRequestError("Delete failed")

            with pytest.raises((BlobRequestError, Exception)):
                await storage.delete_file(url)

    @pytest.mark.asyncio
    async def test_get_file_metadata_success(self, storage, mock_head_response):
        """Test successful metadata retrieval"""
        url = "https://blob.vercel-storage.com/test-file.txt"

        with patch("app.services.storage.head", new_callable=AsyncMock) as mock_head:
            mock_head.return_value = mock_head_response

            result = await storage.get_file_metadata(url)

            assert result["url"] == mock_head_response.url
            assert result["size"] == mock_head_response.size
            assert result["uploaded_at"] == mock_head_response.uploadedAt
            assert result["content_type"] == mock_head_response.contentType

            mock_head.assert_called_once_with(url, options={"token": "test-token"})

    @pytest.mark.asyncio
    async def test_get_file_metadata_not_found(self, storage):
        """Test metadata retrieval for non-existent file"""
        url = "https://blob.vercel-storage.com/missing-file.txt"

        with patch("app.services.storage.head", new_callable=AsyncMock) as mock_head:
            mock_head.side_effect = BlobRequestError("Not found")

            result = await storage.get_file_metadata(url)

            assert result is None

    @pytest.mark.asyncio
    async def test_get_file_metadata_no_token(self):
        """Test get metadata fails without token"""
        storage = StorageService()
        storage.token = ""

        with pytest.raises(ValueError, match="Vercel Blob token not configured"):
            await storage.get_file_metadata("https://example.com/file.txt")

    @pytest.mark.asyncio
    async def test_generate_download_url(self, storage):
        """Test download URL generation"""
        url = "https://blob.vercel-storage.com/test-file.txt"

        download_url = await storage.generate_download_url(url)

        assert download_url == url

    @pytest.mark.asyncio
    async def test_cleanup_old_files_success(self, storage):
        """Test cleanup of multiple files"""
        urls = [
            "https://blob.vercel-storage.com/file1.txt",
            "https://blob.vercel-storage.com/file2.txt",
            "https://blob.vercel-storage.com/file3.txt",
        ]

        with patch("app.services.storage.delete", new_callable=AsyncMock):
            result = await storage.cleanup_old_files(urls)

            assert len(result["deleted"]) == 3
            assert len(result["failed"]) == 0
            assert result["deleted"] == urls

    @pytest.mark.asyncio
    async def test_cleanup_old_files_partial_failure(self, storage):
        """Test cleanup with some failures"""
        urls = [
            "https://blob.vercel-storage.com/file1.txt",
            "https://blob.vercel-storage.com/file2.txt",
            "https://blob.vercel-storage.com/file3.txt",
        ]

        with patch("app.services.storage.delete", new_callable=AsyncMock) as mock_delete:
            # Make second file fail
            mock_delete.side_effect = [
                None,
                BlobRequestError("Delete failed"),
                None,
            ]

            result = await storage.cleanup_old_files(urls)

            assert len(result["deleted"]) == 2
            assert len(result["failed"]) == 1
            assert urls[1] in result["failed"]

    def test_get_file_size_mb(self, storage):
        """Test file size conversion to MB"""
        size_bytes = 1024 * 1024  # 1 MB
        size_mb = storage.get_file_size_mb(size_bytes)
        assert size_mb == 1.0

        size_bytes = 5 * 1024 * 1024  # 5 MB
        size_mb = storage.get_file_size_mb(size_bytes)
        assert size_mb == 5.0

    def test_validate_file_size_within_limit(self, storage):
        """Test file size validation within limit"""
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100

            # 50 MB - should pass
            size_bytes = 50 * 1024 * 1024
            assert storage.validate_file_size(size_bytes) is True

    def test_validate_file_size_exceeds_limit(self, storage):
        """Test file size validation exceeding limit"""
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100

            # 150 MB - should fail
            size_bytes = 150 * 1024 * 1024
            assert storage.validate_file_size(size_bytes) is False

    def test_validate_file_size_at_limit(self, storage):
        """Test file size validation at exact limit"""
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.max_file_size_mb = 100

            # Exactly 100 MB - should pass
            size_bytes = 100 * 1024 * 1024
            assert storage.validate_file_size(size_bytes) is True

    def test_singleton_instance(self):
        """Test that storage_service is a singleton instance"""
        assert isinstance(storage_service, StorageService)
