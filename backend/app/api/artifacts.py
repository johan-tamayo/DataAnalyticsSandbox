"""Artifact retrieval API endpoints"""

import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Session, Artifact
from app.schemas.artifact import ArtifactResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/sessions/{session_id}/artifacts",
    response_model=List[ArtifactResponse],
    summary="Get session artifacts",
    description="Get all artifacts generated in a session"
)
async def get_session_artifacts(
    session_id: UUID,
    limit: int = Query(100, ge=1, le=500, description="Maximum number of artifacts to return"),
    offset: int = Query(0, ge=0, description="Number of artifacts to skip"),
    db: AsyncSession = Depends(get_db)
) -> List[ArtifactResponse]:
    """Get all artifacts in a session"""
    # Verify session exists
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Get artifacts with pagination
    result = await db.execute(
        select(Artifact)
        .where(Artifact.session_id == session_id)
        .order_by(Artifact.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    artifacts = result.scalars().all()
    
    logger.info(f"Retrieved {len(artifacts)} artifacts for session {session_id}")
    return [ArtifactResponse.model_validate(artifact) for artifact in artifacts]


@router.get(
    "/artifacts/{artifact_id}",
    response_model=ArtifactResponse,
    summary="Get artifact metadata",
    description="Get metadata for a specific artifact"
)
async def get_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> ArtifactResponse:
    """Get artifact metadata by ID"""
    result = await db.execute(
        select(Artifact).where(Artifact.id == artifact_id)
    )
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    return ArtifactResponse.model_validate(artifact)


@router.get(
    "/artifacts/{artifact_id}/download",
    summary="Download artifact",
    description="Redirect to the artifact's blob storage URL for download"
)
async def download_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> RedirectResponse:
    """Download an artifact (redirects to blob storage URL)"""
    result = await db.execute(
        select(Artifact).where(Artifact.id == artifact_id)
    )
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    logger.info(f"Redirecting to download artifact {artifact_id}: {artifact.filename}")
    # Redirect to the blob URL for download
    return RedirectResponse(url=artifact.blob_url)
