"""Vercel Blob storage service for file uploads and management"""

import logging
import asyncio
from typing import Optional, BinaryIO
from datetime import datetime, timedelta
import httpx

from ..config import settings

logger = logging.getLogger(__name__)

# Custom exceptions
class BlobError(Exception):
    """Base exception for blob storage errors"""
    pass


class StorageService:
    """Service for managing file storage with Vercel Blob"""

    def __init__(self):
        """Initialize the storage service"""
        self.token = settings.vercel_blob_token
        self.api_url = "https://blob.vercel-storage.com"
        if not self.token:
            logger.warning("VERCEL_BLOB_TOKEN not configured")

    async def upload_file(
        self,
        file_content: BinaryIO,
        filename: str,
        content_type: Optional[str] = None,
        folder: Optional[str] = None,
    ) -> dict:
        """
        Upload a file to Vercel Blob storage

        Args:
            file_content: File-like object containing the file data
            filename: Name of the file
            content_type: MIME type of the file (optional)
            folder: Optional folder path to organize files

        Returns:
            Dictionary containing:
                - url: Public URL of the uploaded file
                - pathname: Path of the file in blob storage
                - size: Size of the file in bytes
                - uploaded_at: Timestamp of upload

        Raises:
            BlobError: If upload fails
            ValueError: If token is not configured
        """
        if not self.token:
            raise ValueError("Vercel Blob token not configured")

        try:
            # Construct the path with optional folder
            path = f"{folder}/{filename}" if folder else filename

            # Read file content
            content = file_content.read()

            # Upload using REST API
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.put(
                    f"{self.api_url}/{path}",
                    headers={
                        "Authorization": f"Bearer {self.token}",
                        "Content-Type": content_type or "application/octet-stream",
                    },
                    content=content,
                    timeout=60.0,
                )

                if response.status_code not in (200, 201):
                    error_detail = response.text
                    raise BlobError(f"Upload failed (HTTP {response.status_code}): {error_detail}")

                result = response.json()

            logger.info(f"File uploaded successfully: {result.get('url', path)}")

            return {
                "url": result.get("url", f"{self.api_url}/{path}"),
                "pathname": path,
                "size": result.get("size", len(content)),
                "uploaded_at": datetime.utcnow().isoformat(),
            }

        except BlobError as e:
            logger.error(f"Blob upload error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during file upload: {str(e)}")
            raise

    async def upload_file_from_bytes(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: Optional[str] = None,
        folder: Optional[str] = None,
    ) -> dict:
        """
        Upload a file from bytes to Vercel Blob storage

        Args:
            file_bytes: Bytes content of the file
            filename: Name of the file
            content_type: MIME type of the file (optional)
            folder: Optional folder path to organize files

        Returns:
            Dictionary containing url, pathname, size, and uploaded_at

        Raises:
            BlobError: If upload fails
            ValueError: If token is not configured
        """
        if not self.token:
            raise ValueError("Vercel Blob token not configured")

        try:
            # Construct the path with optional folder
            path = f"{folder}/{filename}" if folder else filename

            # Upload using REST API
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.put(
                    f"{self.api_url}/{path}",
                    headers={
                        "Authorization": f"Bearer {self.token}",
                        "Content-Type": content_type or "application/octet-stream",
                    },
                    content=file_bytes,
                    timeout=60.0,
                )

                if response.status_code not in (200, 201):
                    error_detail = response.text
                    raise BlobError(f"Upload failed (HTTP {response.status_code}): {error_detail}")

                result = response.json()

            logger.info(f"File uploaded successfully from bytes: {result.get('url', path)}")

            return {
                "url": result.get("url", f"{self.api_url}/{path}"),
                "pathname": path,
                "size": result.get("size", len(file_bytes)),
                "uploaded_at": datetime.utcnow().isoformat(),
            }

        except BlobError as e:
            logger.error(f"Blob upload error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during file upload: {str(e)}")
            raise

    async def delete_file(self, url: str) -> bool:
        """
        Delete a file from Vercel Blob storage

        Args:
            url: The blob URL to delete

        Returns:
            True if deletion was successful

        Raises:
            BlobError: If deletion fails
            ValueError: If token is not configured
        """
        if not self.token:
            raise ValueError("Vercel Blob token not configured")

        try:
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.delete(
                    url,
                    headers={"Authorization": f"Bearer {self.token}"},
                    timeout=30.0,
                )

                if response.status_code not in (200, 204):
                    error_detail = response.text
                    raise BlobError(f"Delete failed (HTTP {response.status_code}): {error_detail}")

            logger.info(f"File deleted successfully: {url}")
            return True

        except BlobError as e:
            logger.error(f"Blob deletion error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during file deletion: {str(e)}")
            raise

    async def get_file_metadata(self, url: str) -> Optional[dict]:
        """
        Get metadata for a file in Vercel Blob storage

        Args:
            url: The blob URL to get metadata for

        Returns:
            Dictionary containing:
                - url: The blob URL
                - size: Size in bytes
                - uploaded_at: Upload timestamp
                - content_type: MIME type
            Returns None if file doesn't exist

        Raises:
            ValueError: If token is not configured
        """
        if not self.token:
            raise ValueError("Vercel Blob token not configured")

        try:
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.head(
                    url,
                    headers={"Authorization": f"Bearer {self.token}"},
                    timeout=30.0,
                )

                if response.status_code not in (200, 204):
                    logger.warning(f"File not found or inaccessible (HTTP {response.status_code})")
                    return None

                # Extract metadata from headers
                content_length = response.headers.get("content-length", "0")
                content_type = response.headers.get("content-type", "")
                last_modified = response.headers.get("last-modified", "")

                return {
                    "url": url,
                    "size": int(content_length) if content_length.isdigit() else 0,
                    "uploaded_at": last_modified,
                    "content_type": content_type,
                }

        except BlobError as e:
            logger.warning(f"File not found or error getting metadata: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting file metadata: {str(e)}")
            return None

    async def generate_download_url(
        self,
        url: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        """
        Generate a signed URL for downloading a file

        Note: Vercel Blob files with 'public' access don't need signed URLs.
        This method is provided for potential future use with private files.

        Args:
            url: The blob URL
            expires_in_seconds: How long the URL should be valid (default: 1 hour)

        Returns:
            The download URL (currently returns the original URL for public files)
        """
        # For public files, return the URL as-is
        # If using private access in the future, implement signed URL logic here
        return url

    async def cleanup_old_files(
        self,
        urls: list[str],
    ) -> dict:
        """
        Delete multiple files from storage (cleanup utility)

        Args:
            urls: List of blob URLs to delete

        Returns:
            Dictionary with:
                - deleted: List of successfully deleted URLs
                - failed: List of URLs that failed to delete
        """
        deleted = []
        failed = []

        for url in urls:
            try:
                await self.delete_file(url)
                deleted.append(url)
            except Exception as e:
                logger.error(f"Failed to delete {url}: {str(e)}")
                failed.append(url)

        logger.info(
            f"Cleanup complete: {len(deleted)} deleted, {len(failed)} failed"
        )

        return {
            "deleted": deleted,
            "failed": failed,
        }

    def get_file_size_mb(self, size_bytes: int) -> float:
        """
        Convert file size from bytes to megabytes

        Args:
            size_bytes: Size in bytes

        Returns:
            Size in megabytes
        """
        return size_bytes / (1024 * 1024)

    def validate_file_size(self, size_bytes: int) -> bool:
        """
        Validate if file size is within allowed limits

        Args:
            size_bytes: Size in bytes

        Returns:
            True if file size is acceptable
        """
        max_size_bytes = settings.max_file_size_mb * 1024 * 1024
        return size_bytes <= max_size_bytes


# Create a singleton instance
storage_service = StorageService()
