"""Session management API endpoints"""

import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Session, Project, Message, UploadedFile, Artifact
from app.schemas.session import (
    SessionCreate,
    SessionUpdate,
    SessionResponse,
    SessionDetailResponse,
    RecentSessionResponse,
)
from app.services.storage import storage_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/sessions/recent",
    response_model=List[RecentSessionResponse],
    summary="List recent sessions",
    description="Get the most recently updated sessions across all projects",
)
async def list_recent_sessions(
    limit: int = 10, db: AsyncSession = Depends(get_db)
) -> List[RecentSessionResponse]:
    """List recent sessions across all projects, ordered by updated_at descending"""
    result = await db.execute(
        select(Session, Project.name.label("project_name"))
        .join(Project, Session.project_id == Project.id)
        .order_by(Session.updated_at.desc())
        .limit(limit)
    )
    rows = result.all()

    return [
        RecentSessionResponse(
            id=session.id,
            project_id=session.project_id,
            name=session.name,
            description=session.description,
            created_at=session.created_at,
            updated_at=session.updated_at,
            project_name=project_name,
        )
        for session, project_name in rows
    ]


@router.post(
    "/projects/{project_id}/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new session",
    description="Create a new analysis session within a project",
)
async def create_session(
    project_id: UUID, session_data: SessionCreate, db: AsyncSession = Depends(get_db)
) -> SessionResponse:
    """Create a new session in a project"""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Create session
    session = Session(
        project_id=project_id, name=session_data.name, description=session_data.description
    )

    db.add(session)
    await db.commit()
    await db.refresh(session)

    return SessionResponse.model_validate(session)


@router.get(
    "/projects/{project_id}/sessions",
    response_model=List[SessionResponse],
    summary="List project sessions",
    description="Get all sessions for a specific project",
)
async def list_project_sessions(
    project_id: UUID, db: AsyncSession = Depends(get_db)
) -> List[SessionResponse]:
    """List all sessions in a project"""
    # Verify project exists
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Get sessions
    result = await db.execute(
        select(Session).where(Session.project_id == project_id).order_by(Session.updated_at.desc())
    )
    sessions = result.scalars().all()

    return [SessionResponse.model_validate(session) for session in sessions]


@router.get(
    "/sessions/{session_id}",
    response_model=SessionDetailResponse,
    summary="Get session details",
    description="Get detailed information about a session including message, file, and artifact counts",
)
async def get_session(
    session_id: UUID, db: AsyncSession = Depends(get_db)
) -> SessionDetailResponse:
    """Get session by ID with detailed information"""
    # Get session
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Get counts for related entities
    message_count_result = await db.execute(
        select(func.count(Message.id)).where(Message.session_id == session_id)
    )
    message_count = message_count_result.scalar() or 0

    file_count_result = await db.execute(
        select(func.count(UploadedFile.id)).where(UploadedFile.session_id == session_id)
    )
    file_count = file_count_result.scalar() or 0

    artifact_count_result = await db.execute(
        select(func.count(Artifact.id)).where(Artifact.session_id == session_id)
    )
    artifact_count = artifact_count_result.scalar() or 0

    # Create response with counts
    session_dict = {
        "id": session.id,
        "project_id": session.project_id,
        "name": session.name,
        "description": session.description,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "message_count": message_count,
        "file_count": file_count,
        "artifact_count": artifact_count,
    }

    return SessionDetailResponse(**session_dict)


@router.put(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    summary="Update session",
    description="Update an existing session's name or description",
)
async def update_session(
    session_id: UUID, session_data: SessionUpdate, db: AsyncSession = Depends(get_db)
) -> SessionResponse:
    """Update session"""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Update fields if provided
    if session_data.name is not None:
        session.name = session_data.name
    if session_data.description is not None:
        session.description = session_data.description

    await db.commit()
    await db.refresh(session)

    return SessionResponse.model_validate(session)


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete session",
    description="Delete a session and all its associated data (messages, files, artifacts)",
)
async def delete_session(session_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    """Delete session and all associated data"""
    # Load session with files and artifacts for cleanup
    result = await db.execute(
        select(Session)
        .where(Session.id == session_id)
        .options(selectinload(Session.uploaded_files), selectinload(Session.artifacts))
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Collect all blob URLs to delete
    blob_urls = []

    # Add uploaded files
    for file in session.uploaded_files:
        blob_urls.append(file.blob_url)

    # Add artifacts
    for artifact in session.artifacts:
        blob_urls.append(artifact.blob_url)

    # Delete files from Blob storage
    if blob_urls:
        logger.info(f"Deleting {len(blob_urls)} files from Blob storage for session {session_id}")
        try:
            cleanup_result = await storage_service.cleanup_old_files(blob_urls)
            logger.info(
                f"Blob cleanup complete: {len(cleanup_result['deleted'])} deleted, {len(cleanup_result['failed'])} failed"
            )
        except Exception as e:
            logger.error(f"Failed to cleanup blob storage for session {session_id}: {str(e)}")

    # Delete session from database (cascade will delete related records)
    await db.delete(session)
    await db.commit()
