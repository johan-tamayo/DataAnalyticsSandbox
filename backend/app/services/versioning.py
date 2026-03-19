"""Versioning service for creating and restoring session snapshots"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Version, Session, Message, UploadedFile, Artifact, CodeExecution
from app.models.message import MessageRole
from app.models.code_execution import ExecutionStatus
from app.models.artifact import ArtifactType


class VersioningService:
    """Service for managing session versions and snapshots"""

    @staticmethod
    async def create_snapshot(
        db: AsyncSession, session_id: UUID, name: str, description: Optional[str] = None
    ) -> Version:
        """
        Create a deep snapshot of the current session state.
        Stores full entity data so that restore can recreate deleted entities.
        """
        result = await db.execute(select(Session).where(Session.id == session_id))
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError(f"Session with id {session_id} not found")

        # Snapshot messages with full data
        msg_result = await db.execute(select(Message).where(Message.session_id == session_id))
        messages = [
            {
                "id": str(m.id),
                "session_id": str(m.session_id),
                "role": m.role.value,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
                "updated_at": m.updated_at.isoformat(),
            }
            for m in msg_result.scalars().all()
        ]

        # Snapshot uploaded files (IDs only — files are never deleted on restore)
        file_result = await db.execute(
            select(UploadedFile.id).where(UploadedFile.session_id == session_id)
        )
        file_ids = [str(fid) for fid, in file_result.all()]

        # Snapshot code executions with full data
        exec_result = await db.execute(
            select(CodeExecution).join(Message).where(Message.session_id == session_id)
        )
        executions = [
            {
                "id": str(e.id),
                "message_id": str(e.message_id),
                "code": e.code,
                "status": e.status.value,
                "stdout": e.stdout,
                "stderr": e.stderr,
                "error_message": e.error_message,
                "execution_time_ms": e.execution_time_ms,
                "sandbox_execution_id": e.sandbox_execution_id,
                "created_at": e.created_at.isoformat(),
                "updated_at": e.updated_at.isoformat(),
            }
            for e in exec_result.scalars().all()
        ]

        # Snapshot artifacts with full data
        artifact_result = await db.execute(
            select(Artifact).where(Artifact.session_id == session_id)
        )
        artifacts = [
            {
                "id": str(a.id),
                "session_id": str(a.session_id),
                "code_execution_id": str(a.code_execution_id) if a.code_execution_id else None,
                "artifact_type": a.artifact_type.value,
                "filename": a.filename,
                "blob_url": a.blob_url,
                "file_size": a.file_size,
                "mime_type": a.mime_type,
                "created_at": a.created_at.isoformat(),
                "updated_at": a.updated_at.isoformat(),
            }
            for a in artifact_result.scalars().all()
        ]

        snapshot_data = {
            "message_ids": [m["id"] for m in messages],
            "file_ids": file_ids,
            "artifact_ids": [a["id"] for a in artifacts],
            "execution_ids": [e["id"] for e in executions],
            "messages": messages,
            "executions": executions,
            "artifacts": artifacts,
        }

        version = Version(
            session_id=session_id, name=name, description=description, snapshot_data=snapshot_data
        )

        db.add(version)
        await db.commit()
        await db.refresh(version)

        return version

    @staticmethod
    async def get_version(db: AsyncSession, version_id: UUID) -> Optional[Version]:
        """
        Get a version by ID.

        Args:
            db: Database session
            version_id: Version ID

        Returns:
            Version object or None if not found
        """
        result = await db.execute(select(Version).where(Version.id == version_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_version_detail(db: AsyncSession, version_id: UUID) -> Optional[Dict[str, Any]]:
        """
        Get detailed version information.
        Uses embedded snapshot data for messages/executions/artifacts (always accurate),
        and queries DB for files (which are never deleted).
        """
        version = await VersioningService.get_version(db, version_id)
        if not version:
            return None

        snapshot_data = version.snapshot_data

        # Messages, executions, artifacts: prefer embedded data (always complete)
        messages = snapshot_data.get("messages", [])
        executions = snapshot_data.get("executions", [])
        artifacts = snapshot_data.get("artifacts", [])

        # Files: query from DB (files are never deleted on restore)
        file_ids = [UUID(fid) for fid in snapshot_data.get("file_ids", [])]
        files = []
        if file_ids:
            file_result = await db.execute(
                select(UploadedFile).where(UploadedFile.id.in_(file_ids))
            )
            files = [
                {
                    "id": str(f.id),
                    "filename": f.filename,
                    "blob_url": f.blob_url,
                    "file_size": f.file_size,
                    "created_at": f.created_at.isoformat(),
                }
                for f in file_result.scalars().all()
            ]

        return {
            "version": version,
            "messages": messages,
            "files": files,
            "artifacts": artifacts,
            "executions": executions,
        }

    @staticmethod
    async def list_versions(db: AsyncSession, session_id: UUID) -> List[Version]:
        """
        List all versions for a session.

        Args:
            db: Database session
            session_id: Session ID

        Returns:
            List of Version objects ordered by creation time (newest first)
        """
        result = await db.execute(
            select(Version)
            .where(Version.session_id == session_id)
            .order_by(Version.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def restore_version(db: AsyncSession, version_id: UUID) -> Session:
        """
        Restore a session to exactly the state captured in a snapshot.

        This operation:
        1. Deletes entities that exist now but were NOT in the snapshot
        2. Recreates entities that were in the snapshot but no longer exist
        """
        version = await VersioningService.get_version(db, version_id)
        if not version:
            raise ValueError(f"Version with id {version_id} not found")

        session_id = version.session_id
        snapshot_data = version.snapshot_data

        snapshot_message_ids = {UUID(mid) for mid in snapshot_data.get("message_ids", [])}
        snapshot_artifact_ids = {UUID(aid) for aid in snapshot_data.get("artifact_ids", [])}
        snapshot_execution_ids = {UUID(eid) for eid in snapshot_data.get("execution_ids", [])}

        # Current entity IDs
        msg_result = await db.execute(select(Message.id).where(Message.session_id == session_id))
        current_message_ids = {msg_id for msg_id, in msg_result.all()}

        artifact_result = await db.execute(
            select(Artifact.id).where(Artifact.session_id == session_id)
        )
        current_artifact_ids = {artifact_id for artifact_id, in artifact_result.all()}

        execution_result = await db.execute(
            select(CodeExecution.id).join(Message).where(Message.session_id == session_id)
        )
        current_execution_ids = {exec_id for exec_id, in execution_result.all()}

        # --- Phase 1: Delete entities not in snapshot ---
        artifacts_to_delete = current_artifact_ids - snapshot_artifact_ids
        executions_to_delete = current_execution_ids - snapshot_execution_ids
        messages_to_delete = current_message_ids - snapshot_message_ids

        if artifacts_to_delete:
            await db.execute(delete(Artifact).where(Artifact.id.in_(artifacts_to_delete)))
        if executions_to_delete:
            await db.execute(
                delete(CodeExecution).where(CodeExecution.id.in_(executions_to_delete))
            )
        if messages_to_delete:
            await db.execute(delete(Message).where(Message.id.in_(messages_to_delete)))

        # --- Phase 2: Recreate missing entities from snapshot data ---
        missing_message_ids = snapshot_message_ids - current_message_ids
        missing_execution_ids = snapshot_execution_ids - current_execution_ids
        missing_artifact_ids = snapshot_artifact_ids - current_artifact_ids

        # Recreate messages first (executions and artifacts depend on them)
        if missing_message_ids and "messages" in snapshot_data:
            for m_data in snapshot_data["messages"]:
                if UUID(m_data["id"]) in missing_message_ids:
                    msg = Message(
                        id=UUID(m_data["id"]),
                        session_id=UUID(m_data["session_id"]),
                        role=MessageRole(m_data["role"]),
                        content=m_data["content"],
                    )
                    msg.created_at = datetime.fromisoformat(m_data["created_at"])
                    msg.updated_at = datetime.fromisoformat(m_data["updated_at"])
                    db.add(msg)
            await db.flush()

        # Recreate code executions (artifacts depend on them)
        if missing_execution_ids and "executions" in snapshot_data:
            for e_data in snapshot_data["executions"]:
                if UUID(e_data["id"]) in missing_execution_ids:
                    exe = CodeExecution(
                        id=UUID(e_data["id"]),
                        message_id=UUID(e_data["message_id"]),
                        code=e_data["code"],
                        status=ExecutionStatus(e_data["status"]),
                        stdout=e_data.get("stdout"),
                        stderr=e_data.get("stderr"),
                        error_message=e_data.get("error_message"),
                        execution_time_ms=e_data.get("execution_time_ms"),
                        sandbox_execution_id=e_data.get("sandbox_execution_id"),
                    )
                    exe.created_at = datetime.fromisoformat(e_data["created_at"])
                    exe.updated_at = datetime.fromisoformat(e_data["updated_at"])
                    db.add(exe)
            await db.flush()

        # Recreate artifacts
        if missing_artifact_ids and "artifacts" in snapshot_data:
            for a_data in snapshot_data["artifacts"]:
                if UUID(a_data["id"]) in missing_artifact_ids:
                    art = Artifact(
                        id=UUID(a_data["id"]),
                        session_id=UUID(a_data["session_id"]),
                        code_execution_id=(
                            UUID(a_data["code_execution_id"])
                            if a_data.get("code_execution_id")
                            else None
                        ),
                        artifact_type=ArtifactType(a_data["artifact_type"]),
                        filename=a_data["filename"],
                        blob_url=a_data["blob_url"],
                        file_size=a_data["file_size"],
                        mime_type=a_data["mime_type"],
                    )
                    art.created_at = datetime.fromisoformat(a_data["created_at"])
                    art.updated_at = datetime.fromisoformat(a_data["updated_at"])
                    db.add(art)

        await db.commit()

        result = await db.execute(select(Session).where(Session.id == session_id))
        session = result.scalar_one()

        return session

    @staticmethod
    async def delete_version(db: AsyncSession, version_id: UUID) -> bool:
        """
        Delete a version snapshot.

        Args:
            db: Database session
            version_id: Version ID to delete

        Returns:
            True if deleted, False if not found
        """
        version = await VersioningService.get_version(db, version_id)
        if not version:
            return False

        await db.delete(version)
        await db.commit()

        return True

    @staticmethod
    async def compare_versions(
        db: AsyncSession, version_id_1: UUID, version_id_2: UUID
    ) -> Dict[str, Any]:
        """
        Compare two versions and return the differences.

        Args:
            db: Database session
            version_id_1: First version ID
            version_id_2: Second version ID

        Returns:
            Dictionary with comparison data

        Raises:
            ValueError: If either version not found or versions from different sessions
        """
        version1 = await VersioningService.get_version(db, version_id_1)
        version2 = await VersioningService.get_version(db, version_id_2)

        if not version1:
            raise ValueError(f"Version with id {version_id_1} not found")
        if not version2:
            raise ValueError(f"Version with id {version_id_2} not found")

        if version1.session_id != version2.session_id:
            raise ValueError("Cannot compare versions from different sessions")

        # Convert to sets for comparison
        v1_messages = set(version1.snapshot_data.get("message_ids", []))
        v2_messages = set(version2.snapshot_data.get("message_ids", []))

        v1_files = set(version1.snapshot_data.get("file_ids", []))
        v2_files = set(version2.snapshot_data.get("file_ids", []))

        v1_artifacts = set(version1.snapshot_data.get("artifact_ids", []))
        v2_artifacts = set(version2.snapshot_data.get("artifact_ids", []))

        v1_executions = set(version1.snapshot_data.get("execution_ids", []))
        v2_executions = set(version2.snapshot_data.get("execution_ids", []))

        return {
            "version_1": {
                "id": str(version1.id),
                "name": version1.name,
                "created_at": version1.created_at.isoformat(),
            },
            "version_2": {
                "id": str(version2.id),
                "name": version2.name,
                "created_at": version2.created_at.isoformat(),
            },
            "differences": {
                "messages": {
                    "added_in_v2": list(v2_messages - v1_messages),
                    "removed_in_v2": list(v1_messages - v2_messages),
                    "total_v1": len(v1_messages),
                    "total_v2": len(v2_messages),
                },
                "files": {
                    "added_in_v2": list(v2_files - v1_files),
                    "removed_in_v2": list(v1_files - v2_files),
                    "total_v1": len(v1_files),
                    "total_v2": len(v2_files),
                },
                "artifacts": {
                    "added_in_v2": list(v2_artifacts - v1_artifacts),
                    "removed_in_v2": list(v1_artifacts - v2_artifacts),
                    "total_v1": len(v1_artifacts),
                    "total_v2": len(v2_artifacts),
                },
                "executions": {
                    "added_in_v2": list(v2_executions - v1_executions),
                    "removed_in_v2": list(v1_executions - v2_executions),
                    "total_v1": len(v1_executions),
                    "total_v2": len(v2_executions),
                },
            },
        }
