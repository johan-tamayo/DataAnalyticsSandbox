"""Message schemas for API request/response validation"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.message import MessageRole
from app.models.code_execution import ExecutionStatus
from app.models.artifact import ArtifactType


class MessageBase(BaseModel):
    """Base message schema with common fields"""

    role: MessageRole = Field(..., description="Message role (user, assistant, system)")
    content: str = Field(..., min_length=1, description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a new message"""

    pass


class ArtifactNested(BaseModel):
    """Artifact data nested inside a code execution response."""

    id: UUID
    artifact_type: ArtifactType
    filename: str
    blob_url: str
    file_size: int
    mime_type: str

    model_config = {"from_attributes": True}


class CodeExecutionNested(BaseModel):
    """Code execution data nested inside a message response."""

    id: UUID
    code: str
    status: ExecutionStatus
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    error_message: Optional[str] = None
    execution_time_ms: Optional[float] = None
    artifacts: List[ArtifactNested] = []

    model_config = {"from_attributes": True}


class MessageResponse(MessageBase):
    """Schema for message response, optionally including execution + artifacts."""

    id: UUID = Field(..., description="Message ID")
    session_id: UUID = Field(..., description="Session ID")
    code_execution: Optional[CodeExecutionNested] = Field(
        None, description="Associated code execution with artifacts"
    )
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}
