"""Schemas for share-link API request/response validation"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.message import MessageResponse
from app.schemas.file import FileResponse
from app.schemas.session import SessionResponse


class ShareCreate(BaseModel):
    """Request body when creating a share link"""

    message_id: UUID = Field(
        ..., description="Share the session up to (and including) this message"
    )
    title: Optional[str] = Field(
        None, max_length=255, description="Optional title; defaults to session name"
    )
    description: Optional[str] = Field(None, description="Optional description")


class ShareResponse(BaseModel):
    """Metadata about a share link (returned on create / list)"""

    id: UUID
    session_id: UUID
    up_to_message_id: UUID
    share_token: str
    title: str
    description: Optional[str] = None
    is_public: bool
    view_count: int
    expires_at: datetime
    created_at: datetime
    share_url: str = Field(..., description="Full URL visitors use to view the shared content")

    model_config = {"from_attributes": True}


class SharedContentResponse(BaseModel):
    """Public payload returned when a visitor opens a share link"""

    share: ShareResponse
    session: SessionResponse
    messages: List[MessageResponse]
    files: List[FileResponse]


class ForkResponse(BaseModel):
    """Returned after forking a shared session"""

    project_id: UUID = Field(..., description="Project the new session belongs to")
    session_id: UUID = Field(..., description="Newly created session ID")
    session_name: str = Field(..., description="Name of the new session")
    message_count: int = Field(..., description="Number of messages copied")
    file_count: int = Field(..., description="Number of files copied")
