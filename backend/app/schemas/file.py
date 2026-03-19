"""File schemas for API request/response validation"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field


class FileUploadResponse(BaseModel):
    """Schema for file upload response"""

    id: UUID = Field(..., description="File ID")
    filename: str = Field(..., description="Stored filename")
    original_filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type of the file")
    blob_url: str = Field(..., description="Vercel Blob storage URL")
    created_at: datetime = Field(..., description="Upload timestamp")

    model_config = {"from_attributes": True}


class FileResponse(FileUploadResponse):
    """Schema for file response with metadata"""

    session_id: UUID = Field(..., description="Parent session ID")
    file_metadata: Optional[Dict[str, Any]] = Field(None, description="File metadata (columns, dtypes, row count, etc.)")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}
