"""File upload and management API endpoints"""

import io
import logging
from typing import List
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Session, UploadedFile as UploadedFileModel
from app.schemas.file import FileUploadResponse, FileResponse
from app.services.storage import storage_service
from app.config import settings
from app.utils.file_parser import extract_file_schema
from app.utils.exceptions import FileParsingException

logger = logging.getLogger(__name__)

router = APIRouter()


def _validate_file_type(filename: str) -> bool:
    """Validate that the file type is supported"""
    allowed_extensions = {".csv", ".tsv", ".xlsx", ".xls"}
    return any(filename.lower().endswith(ext) for ext in allowed_extensions)


def _get_mime_type(filename: str) -> str:
    """Get MIME type based on file extension"""
    if filename.lower().endswith(".csv"):
        return "text/csv"
    elif filename.lower().endswith(".tsv"):
        return "text/tab-separated-values"
    elif filename.lower().endswith((".xlsx", ".xls")):
        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        return "application/octet-stream"


@router.post(
    "/sessions/{session_id}/files",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload file",
    description="Upload a CSV, TSV, or Excel file to a session"
)
async def upload_file(
    session_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
) -> FileUploadResponse:
    """Upload a file to a session"""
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
    
    # Validate file type
    if not _validate_file_type(file.filename or ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only CSV, TSV, and Excel files are supported."
        )
    
    # Read file content
    file_content = await file.read()
    file_size = len(file_content)
    
    # Validate file size
    if not storage_service.validate_file_size(file_size):
        max_size_mb = settings.max_file_size_mb
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {max_size_mb}MB"
        )
    
    # Generate unique filename with timestamp
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    original_filename = file.filename or "unnamed_file"
    filename = f"{timestamp}_{original_filename}"
    
    # Get MIME type
    mime_type = file.content_type or _get_mime_type(original_filename)
    
    try:
        # Upload to Vercel Blob
        upload_result = await storage_service.upload_file_from_bytes(
            file_bytes=file_content,
            filename=filename,
            content_type=mime_type,
            folder=f"sessions/{session_id}"
        )
        
        # Extract file metadata (schema, columns, dtypes, row count)
        file_metadata = None
        try:
            metadata_result = extract_file_schema(io.BytesIO(file_content), original_filename)
            file_metadata = metadata_result
            logger.info(f"Extracted metadata for file {original_filename}: {metadata_result.get('row_count')} rows, {metadata_result.get('column_count')} columns")
        except FileParsingException as e:
            logger.warning(f"Failed to extract file metadata for {original_filename}: {str(e)}")
        except Exception as e:
            logger.warning(f"Unexpected error extracting file metadata: {str(e)}")
        
        # Create database record
        uploaded_file = UploadedFileModel(
            session_id=session_id,
            filename=filename,
            original_filename=original_filename,
            blob_url=upload_result["url"],
            file_size=file_size,
            mime_type=mime_type,
            file_metadata=file_metadata
        )
        
        db.add(uploaded_file)
        await db.commit()
        await db.refresh(uploaded_file)
        
        return FileUploadResponse.model_validate(uploaded_file)
        
    except Exception as e:
        logger.error(f"File upload failed for session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload file. Please try again."
        )


@router.get(
    "/sessions/{session_id}/files",
    response_model=List[FileResponse],
    summary="List session files",
    description="Get all files uploaded to a session"
)
async def list_session_files(
    session_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> List[FileResponse]:
    """List all files in a session"""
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
    
    # Get files
    result = await db.execute(
        select(UploadedFileModel)
        .where(UploadedFileModel.session_id == session_id)
        .order_by(UploadedFileModel.created_at.desc())
    )
    files = result.scalars().all()
    
    return [FileResponse.model_validate(file) for file in files]


@router.get(
    "/files/{file_id}",
    response_model=FileResponse,
    summary="Get file details",
    description="Get details of a specific uploaded file"
)
async def get_file(
    file_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> FileResponse:
    """Get file by ID"""
    result = await db.execute(
        select(UploadedFileModel).where(UploadedFileModel.id == file_id)
    )
    file = result.scalar_one_or_none()
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return FileResponse.model_validate(file)


@router.delete(
    "/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete file",
    description="Delete an uploaded file from storage and database"
)
async def delete_file(
    file_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> None:
    """Delete a file"""
    result = await db.execute(
        select(UploadedFileModel).where(UploadedFileModel.id == file_id)
    )
    file = result.scalar_one_or_none()
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Delete from Vercel Blob storage
    try:
        await storage_service.delete_file(file.blob_url)
        logger.info(f"Deleted file from blob storage: {file.blob_url}")
    except Exception as e:
        logger.error(f"Failed to delete file from storage (blob_url={file.blob_url}): {str(e)}")
    
    # Delete from database
    await db.delete(file)
    await db.commit()
    logger.info(f"Deleted file {file_id} from database")
