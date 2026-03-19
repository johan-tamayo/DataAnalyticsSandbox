"""Artifact schemas for API request/response validation"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.artifact import ArtifactType


class ArtifactBase(BaseModel):
    """Base artifact schema with common fields"""

    artifact_type: ArtifactType = Field(..., description="Type of artifact")
    filename: str = Field(..., min_length=1, max_length=255, description="Artifact filename")
    mime_type: str = Field(..., description="MIME type of the artifact")


class ArtifactCreate(ArtifactBase):
    """Schema for creating a new artifact"""

    session_id: UUID = Field(..., description="Session ID")
    code_execution_id: Optional[UUID] = Field(None, description="Associated code execution ID")
    blob_url: str = Field(..., description="Vercel Blob storage URL")
    file_size: int = Field(..., gt=0, description="File size in bytes")


class ArtifactResponse(ArtifactBase):
    """Schema for artifact response"""

    id: UUID = Field(..., description="Artifact ID")
    session_id: UUID = Field(..., description="Session ID")
    code_execution_id: Optional[UUID] = Field(None, description="Associated code execution ID")
    blob_url: str = Field(..., description="Vercel Blob storage URL")
    file_size: int = Field(..., description="File size in bytes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ArtifactDownloadResponse(BaseModel):
    """Schema for artifact download URL response"""

    artifact_id: UUID = Field(..., description="Artifact ID")
    download_url: str = Field(..., description="Temporary download URL")
    expires_at: Optional[datetime] = Field(None, description="URL expiration timestamp")
