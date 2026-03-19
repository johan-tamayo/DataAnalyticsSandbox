"""Session schemas for API request/response validation"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SessionBase(BaseModel):
    """Base session schema with common fields"""

    name: str = Field(..., min_length=1, max_length=255, description="Session name")
    description: Optional[str] = Field(None, description="Session description")


class SessionCreate(SessionBase):
    """Schema for creating a new session"""

    pass


class SessionUpdate(BaseModel):
    """Schema for updating a session"""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Session name")
    description: Optional[str] = Field(None, description="Session description")


class SessionResponse(SessionBase):
    """Schema for session response"""

    id: UUID = Field(..., description="Session ID")
    project_id: UUID = Field(..., description="Parent project ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class SessionDetailResponse(SessionResponse):
    """Schema for detailed session response with related data"""

    message_count: int = Field(0, description="Number of messages in session")
    file_count: int = Field(0, description="Number of uploaded files")
    artifact_count: int = Field(0, description="Number of artifacts generated")

    model_config = {"from_attributes": True}


class RecentSessionResponse(SessionResponse):
    """Schema for recent session response with project name"""

    project_name: str = Field(..., description="Parent project name")
