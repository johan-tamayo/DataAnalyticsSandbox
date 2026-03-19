"""Session management API endpoints"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Session, Project, Message, UploadedFile, Artifact
from app.schemas.session import SessionCreate, SessionResponse, SessionDetailResponse

router = APIRouter()


@router.post(
    "/projects/{project_id}/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new session",
    description="Create a new analysis session within a project"
)
async def create_session(
    project_id: UUID,
    session_data: SessionCreate,
    db: AsyncSession = Depends(get_db)
) -> SessionResponse:
    """Create a new session in a project"""
    # Verify project exists
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found"
        )
    
    # Create session
    session = Session(
        project_id=project_id,
        name=session_data.name,
        description=session_data.description
    )
    
    db.add(session)
    await db.commit()
    await db.refresh(session)
    
    return SessionResponse.model_validate(session)


@router.get(
    "/projects/{project_id}/sessions",
    response_model=List[SessionResponse],
    summary="List project sessions",
    description="Get all sessions for a specific project"
)
async def list_project_sessions(
    project_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> List[SessionResponse]:
    """List all sessions in a project"""
    # Verify project exists
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found"
        )
    
    # Get sessions
    result = await db.execute(
        select(Session)
        .where(Session.project_id == project_id)
        .order_by(Session.updated_at.desc())
    )
    sessions = result.scalars().all()
    
    return [SessionResponse.model_validate(session) for session in sessions]


@router.get(
    "/sessions/{session_id}",
    response_model=SessionDetailResponse,
    summary="Get session details",
    description="Get detailed information about a session including message, file, and artifact counts"
)
async def get_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> SessionDetailResponse:
    """Get session by ID with detailed information"""
    # Get session
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session with id {session_id} not found"
        )
    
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


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete session",
    description="Delete a session and all its associated data (messages, files, artifacts)"
)
async def delete_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> None:
    """Delete session and all associated data"""
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session with id {session_id} not found"
        )
    
    # TODO: Delete associated files from Vercel Blob storage before deleting session
    # This should be done in a background task or as part of a cleanup service
    
    await db.delete(session)
    await db.commit()
