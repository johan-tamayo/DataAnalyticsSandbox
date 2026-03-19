"""Artifact model"""

from typing import TYPE_CHECKING
import enum

from sqlalchemy import Enum, ForeignKey, String, BigInteger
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

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), nullable=False)
    code_execution_id: Mapped[int | None] = mapped_column(
        ForeignKey("code_executions.id"), nullable=True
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
