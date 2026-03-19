"""Version management API endpoints"""

from typing import List, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.schemas.version import VersionCreate, VersionResponse, VersionDetailResponse
from app.services.versioning import VersioningService

router = APIRouter()


@router.post(
    "/sessions/{session_id}/versions",
    response_model=VersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create version snapshot",
    description="Create a snapshot of the current session state for versioning and rollback"
)
async def create_version(
    session_id: UUID,
    version_data: VersionCreate,
    db: AsyncSession = Depends(get_db)
) -> VersionResponse:
    """Create a version snapshot of the session"""
    try:
        version = await VersioningService.create_snapshot(
            db=db,
            session_id=session_id,
            name=version_data.name,
            description=version_data.description
        )
        return VersionResponse.model_validate(version)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get(
    "/sessions/{session_id}/versions",
    response_model=List[VersionResponse],
    summary="List session versions",
    description="Get all version snapshots for a session"
)
async def list_versions(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> List[VersionResponse]:
    """List all versions for a session"""
    versions = await VersioningService.list_versions(db=db, session_id=session_id)
    return [VersionResponse.model_validate(version) for version in versions]


@router.get(
    "/versions/{version_id}",
    response_model=VersionResponse,
    summary="Get version details",
    description="Get details of a specific version snapshot"
)
async def get_version(
    version_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> VersionResponse:
    """Get version by ID"""
    version = await VersioningService.get_version(db=db, version_id=version_id)
    
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version with id {version_id} not found"
        )
    
    return VersionResponse.model_validate(version)


@router.get(
    "/versions/{version_id}/detail",
    response_model=VersionDetailResponse,
    summary="Get detailed version information",
    description="Get version details including all messages, files, artifacts, and executions"
)
async def get_version_detail(
    version_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> VersionDetailResponse:
    """Get detailed version information with all related entities"""
    detail = await VersioningService.get_version_detail(db=db, version_id=version_id)
    
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version with id {version_id} not found"
        )
    
    version = detail["version"]
    return VersionDetailResponse(
        id=version.id,
        session_id=version.session_id,
        name=version.name,
        description=version.description,
        snapshot_data=version.snapshot_data,
        created_at=version.created_at,
        updated_at=version.updated_at,
        messages=detail["messages"],
        files=detail["files"],
        artifacts=detail["artifacts"],
        executions=detail["executions"],
    )


@router.post(
    "/versions/{version_id}/restore",
    response_model=Dict[str, Any],
    summary="Restore session to version",
    description="Restore a session to a specific version state by removing entities created after this snapshot"
)
async def restore_version(
    version_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Restore session to a specific version"""
    try:
        session = await VersioningService.restore_version(db=db, version_id=version_id)
        return {
            "success": True,
            "message": "Session restored successfully",
            "session_id": str(session.id),
            "version_id": str(version_id)
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.delete(
    "/versions/{version_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete version",
    description="Delete a version snapshot (does not affect session data)"
)
async def delete_version(
    version_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> None:
    """Delete a version snapshot"""
    deleted = await VersioningService.delete_version(db=db, version_id=version_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version with id {version_id} not found"
        )


@router.get(
    "/versions/{version_id_1}/compare/{version_id_2}",
    response_model=Dict[str, Any],
    summary="Compare two versions",
    description="Compare two version snapshots and return the differences"
)
async def compare_versions(
    version_id_1: UUID,
    version_id_2: UUID,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Compare two versions"""
    try:
        comparison = await VersioningService.compare_versions(
            db=db,
            version_id_1=version_id_1,
            version_id_2=version_id_2
        )
        return comparison
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
