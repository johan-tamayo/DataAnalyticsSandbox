"""CodeExecution model"""

from typing import TYPE_CHECKING, List
from uuid import UUID, uuid4
import enum

from sqlalchemy import Enum, ForeignKey, Text, Float
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.message import Message
    from app.models.artifact import Artifact


class ExecutionStatus(str, enum.Enum):
    """Execution status enum"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CodeExecution(Base, TimestampMixin):
    """Code execution record with results"""

    __tablename__ = "code_executions"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True
    )
    message_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("messages.id"), nullable=False, unique=True
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ExecutionStatus] = mapped_column(
        Enum(ExecutionStatus, native_enum=False), nullable=False, default=ExecutionStatus.PENDING
    )
    stdout: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Sandbox execution ID for tracking
    sandbox_execution_id: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    message: Mapped["Message"] = relationship("Message", back_populates="code_execution")
    artifacts: Mapped[List["Artifact"]] = relationship(
        "Artifact", back_populates="code_execution", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<CodeExecution(id={self.id}, status={self.status})>"
