"""Version schemas for API request/response validation"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field


class VersionBase(BaseModel):
    """Base version schema with common fields"""

    name: str = Field(..., min_length=1, max_length=255, description="Version name")
    description: Optional[str] = Field(None, description="Version description")


class VersionCreate(VersionBase):
    """Schema for creating a new version snapshot"""

    pass


class VersionSnapshotData(BaseModel):
    """Schema for snapshot data structure"""

    message_ids: List[UUID] = Field(default_factory=list, description="List of message IDs in this snapshot")
    file_ids: List[UUID] = Field(default_factory=list, description="List of file IDs in this snapshot")
    artifact_ids: List[UUID] = Field(default_factory=list, description="List of artifact IDs in this snapshot")
    execution_ids: List[UUID] = Field(default_factory=list, description="List of execution IDs in this snapshot")


class VersionResponse(VersionBase):
    """Schema for version response"""

    id: UUID = Field(..., description="Version ID")
    session_id: UUID = Field(..., description="Session ID this version belongs to")
    snapshot_data: Dict[str, Any] = Field(..., description="Snapshot data containing IDs of messages, files, artifacts, and executions")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class VersionDetailResponse(VersionResponse):
    """Schema for detailed version response with full entity data"""

    messages: List[Dict[str, Any]] = Field(default_factory=list, description="Messages in this snapshot")
    files: List[Dict[str, Any]] = Field(default_factory=list, description="Files in this snapshot")
    artifacts: List[Dict[str, Any]] = Field(default_factory=list, description="Artifacts in this snapshot")
    executions: List[Dict[str, Any]] = Field(default_factory=list, description="Executions in this snapshot")
