"""UploadedFile model"""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, String, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.session import Session


class UploadedFile(Base, TimestampMixin):
    """Uploaded file metadata with blob storage reference"""

    __tablename__ = "uploaded_files"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    blob_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Store file schema/metadata as JSON (columns, dtypes, row count, etc.)
    file_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    session: Mapped["Session"] = relationship("Session", back_populates="uploaded_files")

    def __repr__(self) -> str:
        return f"<UploadedFile(id={self.id}, filename='{self.filename}')>"
