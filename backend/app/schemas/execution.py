"""Code execution schemas for API request/response validation"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.code_execution import ExecutionStatus


class ExecutionBase(BaseModel):
    """Base execution schema with common fields"""

    code: str = Field(..., min_length=1, description="Python code to execute")


class ExecutionCreate(ExecutionBase):
    """Schema for creating a new code execution"""

    message_id: UUID = Field(..., description="Associated message ID")


class ExecutionUpdate(BaseModel):
    """Schema for updating an execution"""

    status: Optional[ExecutionStatus] = Field(None, description="Execution status")
    stdout: Optional[str] = Field(None, description="Standard output")
    stderr: Optional[str] = Field(None, description="Standard error")
    error_message: Optional[str] = Field(None, description="Error message if execution failed")
    execution_time_ms: Optional[float] = Field(None, description="Execution time in milliseconds")
    sandbox_execution_id: Optional[str] = Field(None, description="E2B sandbox execution ID")


class ExecutionResponse(ExecutionBase):
    """Schema for execution response"""

    id: UUID = Field(..., description="Execution ID")
    message_id: UUID = Field(..., description="Associated message ID")
    status: ExecutionStatus = Field(..., description="Execution status")
    stdout: Optional[str] = Field(None, description="Standard output")
    stderr: Optional[str] = Field(None, description="Standard error")
    error_message: Optional[str] = Field(None, description="Error message if execution failed")
    execution_time_ms: Optional[float] = Field(None, description="Execution time in milliseconds")
    sandbox_execution_id: Optional[str] = Field(None, description="E2B sandbox execution ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ExecutionWithArtifactsResponse(ExecutionResponse):
    """Schema for execution response with artifacts"""

    artifact_count: int = Field(0, description="Number of artifacts generated")
    artifact_ids: List[UUID] = Field(default_factory=list, description="List of artifact IDs")

    model_config = {"from_attributes": True}
