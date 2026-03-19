"""Session model"""

from typing import TYPE_CHECKING, List

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.message import Message
    from app.models.uploaded_file import UploadedFile
    from app.models.artifact import Artifact
    from app.models.version import Version
    from app.models.shared_experiment import SharedExperiment


class Session(Base, TimestampMixin):
    """Analysis session within a project"""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="sessions")
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="session", cascade="all, delete-orphan"
    )
    uploaded_files: Mapped[List["UploadedFile"]] = relationship(
        "UploadedFile", back_populates="session", cascade="all, delete-orphan"
    )
    artifacts: Mapped[List["Artifact"]] = relationship(
        "Artifact", back_populates="session", cascade="all, delete-orphan"
    )
    versions: Mapped[List["Version"]] = relationship(
        "Version", back_populates="session", cascade="all, delete-orphan"
    )
    shared_experiments: Mapped[List["SharedExperiment"]] = relationship(
        "SharedExperiment", back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Session(id={self.id}, name='{self.name}', project_id={self.project_id})>"
