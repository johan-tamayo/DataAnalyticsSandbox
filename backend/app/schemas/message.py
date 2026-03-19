"""Message schemas for API request/response validation"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.message import MessageRole


class MessageBase(BaseModel):
    """Base message schema with common fields"""

    role: MessageRole = Field(..., description="Message role (user, assistant, system)")
    content: str = Field(..., min_length=1, description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a new message"""

    pass


class MessageResponse(MessageBase):
    """Schema for message response"""

    id: UUID = Field(..., description="Message ID")
    session_id: UUID = Field(..., description="Session ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class MessageWithExecutionResponse(MessageResponse):
    """Schema for message response with execution details"""

    execution_id: Optional[UUID] = Field(None, description="Associated code execution ID")
    has_execution: bool = Field(False, description="Whether this message has an associated code execution")

    model_config = {"from_attributes": True}
