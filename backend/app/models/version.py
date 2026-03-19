"""Version model"""

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.session import Session


class Version(Base, TimestampMixin):
    """Snapshots for rollback capability"""

    __tablename__ = "versions"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    session_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Snapshot data stored as JSON
    # Contains: message_ids, file_ids, artifact_ids, execution_ids
    snapshot_data: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="versions")

    def __repr__(self) -> str:
        return f"<Version(id={self.id}, name='{self.name}', session_id={self.session_id})>"
