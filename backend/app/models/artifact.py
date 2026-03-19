"""Artifact model"""

from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import Enum, ForeignKey, String, BigInteger
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.session import Session
    from app.models.code_execution import CodeExecution


class ArtifactType(str, enum.Enum):
    """Artifact type enum"""

    PLOT_PNG = "plot_png"
    PLOT_SVG = "plot_svg"
    PLOT_HTML = "plot_html"
    TABLE_HTML = "table_html"
    TABLE_CSV = "table_csv"
    TEXT = "text"
    JSON = "json"
    OTHER = "other"


class Artifact(Base, TimestampMixin):
    """Generated plots and outputs"""

    __tablename__ = "artifacts"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    session_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False)
    code_execution_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("code_executions.id"), nullable=True
    )
    artifact_type: Mapped[ArtifactType] = mapped_column(
        Enum(ArtifactType, native_enum=False), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    blob_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="artifacts")
    code_execution: Mapped["CodeExecution | None"] = relationship(
        "CodeExecution", back_populates="artifacts"
    )

    def __repr__(self) -> str:
        return f"<Artifact(id={self.id}, type={self.artifact_type}, filename='{self.filename}')>"
