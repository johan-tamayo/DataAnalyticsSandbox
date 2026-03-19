"""SharedExperiment model"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.session import Session


class SharedExperiment(Base, TimestampMixin):
    """Sharing and marketplace functionality"""

    __tablename__ = "shared_experiments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), nullable=False)
    share_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    view_count: Mapped[int] = mapped_column(default=0, nullable=False)

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="shared_experiments")

    def __repr__(self) -> str:
        return f"<SharedExperiment(id={self.id}, token='{self.share_token}', public={self.is_public})>"
