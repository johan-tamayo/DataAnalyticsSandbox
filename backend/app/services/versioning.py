"""Versioning service for creating and restoring session snapshots"""

from typing import List, Dict, Any, Optional
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Version, Session, Message, UploadedFile, 
    Artifact, CodeExecution
)
from app.schemas.version import VersionSnapshotData


class VersioningService:
    """Service for managing session versions and snapshots"""

    @staticmethod
    async def create_snapshot(
        db: AsyncSession,
        session_id: UUID,
        name: str,
        description: Optional[str] = None
    ) -> Version:
        """
        Create a snapshot of the current session state.
        
        Args:
            db: Database session
            session_id: Session ID to snapshot
            name: Name for the version snapshot
            description: Optional description of the snapshot
            
        Returns:
            Created Version object
            
        Raises:
            ValueError: If session not found
        """
        # Verify session exists
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError(f"Session with id {session_id} not found")
        
        # Get all messages for this session
        message_result = await db.execute(
            select(Message.id).where(Message.session_id == session_id)
        )
        message_ids = [msg_id for msg_id, in message_result.all()]
        
        # Get all uploaded files for this session
        file_result = await db.execute(
            select(UploadedFile.id).where(UploadedFile.session_id == session_id)
        )
        file_ids = [file_id for file_id, in file_result.all()]
        
        # Get all artifacts for this session
        artifact_result = await db.execute(
            select(Artifact.id).where(Artifact.session_id == session_id)
        )
        artifact_ids = [artifact_id for artifact_id, in artifact_result.all()]
        
        # Get all code executions through messages
        execution_result = await db.execute(
            select(CodeExecution.id)
            .join(Message)
            .where(Message.session_id == session_id)
        )
        execution_ids = [exec_id for exec_id, in execution_result.all()]
        
        # Create snapshot data
        snapshot_data = {
            "message_ids": [str(mid) for mid in message_ids],
            "file_ids": [str(fid) for fid in file_ids],
            "artifact_ids": [str(aid) for aid in artifact_ids],
            "execution_ids": [str(eid) for eid in execution_ids],
        }
        
        # Create version record
        version = Version(
            session_id=session_id,
            name=name,
            description=description,
            snapshot_data=snapshot_data
        )
        
        db.add(version)
        await db.commit()
        await db.refresh(version)
        
        return version

    @staticmethod
    async def get_version(
        db: AsyncSession,
        version_id: UUID
    ) -> Optional[Version]:
        """
        Get a version by ID.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            Version object or None if not found
        """
        result = await db.execute(
            select(Version).where(Version.id == version_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_version_detail(
        db: AsyncSession,
        version_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed version information including all entities.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            Dictionary with version and all related entities or None if not found
        """
        version = await VersioningService.get_version(db, version_id)
        if not version:
            return None
        
        snapshot_data = version.snapshot_data
        
        # Convert string UUIDs back to UUID objects
        message_ids = [UUID(mid) for mid in snapshot_data.get("message_ids", [])]
        file_ids = [UUID(fid) for fid in snapshot_data.get("file_ids", [])]
        artifact_ids = [UUID(aid) for aid in snapshot_data.get("artifact_ids", [])]
        execution_ids = [UUID(eid) for eid in snapshot_data.get("execution_ids", [])]
        
        # Fetch all related entities
        messages = []
        if message_ids:
            msg_result = await db.execute(
                select(Message).where(Message.id.in_(message_ids))
            )
            messages = [
                {
                    "id": str(msg.id),
                    "role": msg.role.value,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat(),
                }
                for msg in msg_result.scalars().all()
            ]
        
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
        
        artifacts = []
        if artifact_ids:
            artifact_result = await db.execute(
                select(Artifact).where(Artifact.id.in_(artifact_ids))
            )
            artifacts = [
                {
                    "id": str(a.id),
                    "artifact_type": a.artifact_type.value,
                    "filename": a.filename,
                    "blob_url": a.blob_url,
                    "file_size": a.file_size,
                    "mime_type": a.mime_type,
                    "created_at": a.created_at.isoformat(),
                }
                for a in artifact_result.scalars().all()
            ]
        
        executions = []
        if execution_ids:
            exec_result = await db.execute(
                select(CodeExecution).where(CodeExecution.id.in_(execution_ids))
            )
            executions = [
                {
                    "id": str(e.id),
                    "code": e.code,
                    "status": e.status.value,
                    "stdout": e.stdout,
                    "stderr": e.stderr,
                    "error_message": e.error_message,
                    "execution_time_ms": e.execution_time_ms,
                    "created_at": e.created_at.isoformat(),
                }
                for e in exec_result.scalars().all()
            ]
        
        return {
            "version": version,
            "messages": messages,
            "files": files,
            "artifacts": artifacts,
            "executions": executions,
        }

    @staticmethod
    async def list_versions(
        db: AsyncSession,
        session_id: UUID
    ) -> List[Version]:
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
    async def restore_version(
        db: AsyncSession,
        version_id: UUID
    ) -> Session:
        """
        Restore a session to a specific version state.
        
        This operation:
        1. Deletes all current messages, artifacts, and executions not in the snapshot
        2. Keeps the files (they are referenced in snapshot)
        3. Does NOT recreate deleted entities (only removes newer ones)
        
        Args:
            db: Database session
            version_id: Version ID to restore to
            
        Returns:
            Updated Session object
            
        Raises:
            ValueError: If version not found
        """
        # Get version
        version = await VersioningService.get_version(db, version_id)
        if not version:
            raise ValueError(f"Version with id {version_id} not found")
        
        session_id = version.session_id
        snapshot_data = version.snapshot_data
        
        # Convert string UUIDs to UUID objects
        snapshot_message_ids = {UUID(mid) for mid in snapshot_data.get("message_ids", [])}
        snapshot_artifact_ids = {UUID(aid) for aid in snapshot_data.get("artifact_ids", [])}
        snapshot_execution_ids = {UUID(eid) for eid in snapshot_data.get("execution_ids", [])}
        
        # Get all current messages
        msg_result = await db.execute(
            select(Message.id).where(Message.session_id == session_id)
        )
        current_message_ids = {msg_id for msg_id, in msg_result.all()}
        
        # Get all current artifacts
        artifact_result = await db.execute(
            select(Artifact.id).where(Artifact.session_id == session_id)
        )
        current_artifact_ids = {artifact_id for artifact_id, in artifact_result.all()}
        
        # Get all current executions
        execution_result = await db.execute(
            select(CodeExecution.id)
            .join(Message)
            .where(Message.session_id == session_id)
        )
        current_execution_ids = {exec_id for exec_id, in execution_result.all()}
        
        # Determine what to delete (entities not in snapshot)
        messages_to_delete = current_message_ids - snapshot_message_ids
        artifacts_to_delete = current_artifact_ids - snapshot_artifact_ids
        executions_to_delete = current_execution_ids - snapshot_execution_ids
        
        # Delete artifacts first (they reference executions)
        if artifacts_to_delete:
            await db.execute(
                delete(Artifact).where(Artifact.id.in_(artifacts_to_delete))
            )
        
        # Delete executions (they reference messages)
        if executions_to_delete:
            await db.execute(
                delete(CodeExecution).where(CodeExecution.id.in_(executions_to_delete))
            )
        
        # Delete messages
        if messages_to_delete:
            await db.execute(
                delete(Message).where(Message.id.in_(messages_to_delete))
            )
        
        await db.commit()
        
        # Fetch and return updated session
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        session = result.scalar_one()
        
        return session

    @staticmethod
    async def delete_version(
        db: AsyncSession,
        version_id: UUID
    ) -> bool:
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
        db: AsyncSession,
        version_id_1: UUID,
        version_id_2: UUID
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
            }
        }
