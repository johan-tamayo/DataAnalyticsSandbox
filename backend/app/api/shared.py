"""Share-link API endpoints"""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Message, Session, SharedExperiment, UploadedFile
from app.models.project import Project
from app.models.code_execution import CodeExecution
from app.models.artifact import Artifact
from app.schemas.shared import ShareCreate, ShareResponse, SharedContentResponse, ForkResponse
from app.schemas.message import MessageResponse
from app.schemas.file import FileResponse
from app.schemas.session import SessionResponse

logger = logging.getLogger(__name__)

SHARE_TOKEN_BYTES = 32  # 64 hex chars
SHARE_EXPIRY_MINUTES = 10

router = APIRouter()


def _build_share_url(request: Request, token: str) -> str:
    frontend_origin = request.headers.get("origin", "http://localhost:3000")
    return f"{frontend_origin}/shared/{token}"


def _to_share_response(share: SharedExperiment, request: Request) -> ShareResponse:
    return ShareResponse(
        id=share.id,
        session_id=share.session_id,
        up_to_message_id=share.up_to_message_id,
        share_token=share.share_token,
        title=share.title,
        description=share.description,
        is_public=share.is_public,
        view_count=share.view_count,
        expires_at=share.expires_at,
        created_at=share.created_at,
        share_url=_build_share_url(request, share.share_token),
    )


# ── Create ──────────────────────────────────────────────────────────────────


@router.post(
    "/sessions/{session_id}/share",
    response_model=ShareResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a share link",
    description="Generate a public, time-limited share link for a session up to a specific message.",
)
async def create_share_link(
    session_id: UUID,
    body: ShareCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ShareResponse:
    session = (
        await db.execute(select(Session).where(Session.id == session_id))
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    message = (
        await db.execute(
            select(Message).where(Message.id == body.message_id, Message.session_id == session_id)
        )
    ).scalar_one_or_none()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found in this session",
        )

    share = SharedExperiment(
        session_id=session_id,
        up_to_message_id=body.message_id,
        share_token=secrets.token_hex(SHARE_TOKEN_BYTES),
        title=body.title or session.name,
        description=body.description,
        is_public=True,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=SHARE_EXPIRY_MINUTES),
    )
    db.add(share)
    await db.commit()
    await db.refresh(share)

    logger.info(
        "Created share link %s for session %s up to message %s",
        share.share_token,
        session_id,
        body.message_id,
    )
    return _to_share_response(share, request)


# ── List shares for a session ───────────────────────────────────────────────


@router.get(
    "/sessions/{session_id}/shares",
    response_model=List[ShareResponse],
    summary="List share links for a session",
)
async def list_session_shares(
    session_id: UUID,
    request: Request,
    include_expired: bool = Query(False, description="Include expired links"),
    db: AsyncSession = Depends(get_db),
) -> List[ShareResponse]:
    session = (
        await db.execute(select(Session).where(Session.id == session_id))
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    query = select(SharedExperiment).where(SharedExperiment.session_id == session_id)
    if not include_expired:
        query = query.where(SharedExperiment.expires_at > datetime.now(timezone.utc))
    query = query.order_by(SharedExperiment.created_at.desc())

    shares = (await db.execute(query)).scalars().all()
    return [_to_share_response(s, request) for s in shares]


# ── Public: view shared content ─────────────────────────────────────────────


@router.get(
    "/shared/{share_token}",
    response_model=SharedContentResponse,
    summary="View shared content (public)",
    description="Fetch the shared session content. Returns messages from the beginning of the session up to the shared message.",
)
async def get_shared_content(
    share_token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> SharedContentResponse:
    share = (
        await db.execute(
            select(SharedExperiment)
            .where(SharedExperiment.share_token == share_token)
            .options(selectinload(SharedExperiment.session))
        )
    ).scalar_one_or_none()

    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share link not found")

    if share.is_expired:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="Share link has expired")

    # Bump view count
    share.view_count += 1
    await db.commit()
    await db.refresh(share)

    # Get the target message's created_at for the cutoff
    target_msg = (
        await db.execute(select(Message).where(Message.id == share.up_to_message_id))
    ).scalar_one_or_none()
    if not target_msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Target message no longer exists"
        )

    # Fetch messages from start up to (and including) the target
    messages = (
        (
            await db.execute(
                select(Message)
                .where(
                    Message.session_id == share.session_id,
                    Message.created_at <= target_msg.created_at,
                )
                .options(selectinload(Message.code_execution).selectinload(CodeExecution.artifacts))
                .order_by(Message.created_at.asc())
            )
        )
        .scalars()
        .all()
    )

    # Fetch uploaded files for the session (all files visible at share time)
    files = (
        (
            await db.execute(
                select(UploadedFile)
                .where(
                    UploadedFile.session_id == share.session_id,
                    UploadedFile.created_at <= target_msg.created_at,
                )
                .order_by(UploadedFile.created_at.asc())
            )
        )
        .scalars()
        .all()
    )

    return SharedContentResponse(
        share=_to_share_response(share, request),
        session=SessionResponse.model_validate(share.session),
        messages=[MessageResponse.model_validate(m) for m in messages],
        files=[FileResponse.model_validate(f) for f in files],
    )


FORK_PROJECT_NAME = "Forked Sessions"
FORK_PROJECT_DESCRIPTION = "Auto-created project for sessions forked from shared links"


async def _get_or_create_fork_project(db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(Project.name == FORK_PROJECT_NAME))
    project = result.scalar_one_or_none()
    if project:
        return project

    project = Project(name=FORK_PROJECT_NAME, description=FORK_PROJECT_DESCRIPTION)
    db.add(project)
    await db.flush()
    return project


# ── Fork ────────────────────────────────────────────────────────────────────


@router.post(
    "/shared/{share_token}/fork",
    response_model=ForkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Fork a shared session",
    description="Create a new session containing all messages, code, artifacts, and files from the shared link so the visitor can continue chatting.",
)
async def fork_shared_session(
    share_token: str,
    db: AsyncSession = Depends(get_db),
) -> ForkResponse:
    share = (
        await db.execute(
            select(SharedExperiment)
            .where(SharedExperiment.share_token == share_token)
            .options(selectinload(SharedExperiment.session))
        )
    ).scalar_one_or_none()

    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share link not found")
    if share.is_expired:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="Share link has expired")

    # Resolve cutoff timestamp from the target message
    target_msg = (
        await db.execute(select(Message).where(Message.id == share.up_to_message_id))
    ).scalar_one_or_none()
    if not target_msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Target message no longer exists"
        )

    # 1. Get or create the "Forked Sessions" project
    fork_project = await _get_or_create_fork_project(db)

    # 2. Create a new session
    new_session = Session(
        project_id=fork_project.id,
        name=f"{share.session.name} (continued)",
        description="Forked from shared link",
    )
    db.add(new_session)
    await db.flush()

    # 3. Copy messages (preserving order)
    src_messages = (
        (
            await db.execute(
                select(Message)
                .where(
                    Message.session_id == share.session_id,
                    Message.created_at <= target_msg.created_at,
                )
                .options(selectinload(Message.code_execution).selectinload(CodeExecution.artifacts))
                .order_by(Message.created_at.asc())
            )
        )
        .scalars()
        .all()
    )

    for src_msg in src_messages:
        new_msg = Message(
            session_id=new_session.id,
            role=src_msg.role,
            content=src_msg.content,
        )
        db.add(new_msg)
        await db.flush()

        # Copy code execution if present
        if src_msg.code_execution:
            src_exec = src_msg.code_execution
            new_exec = CodeExecution(
                message_id=new_msg.id,
                code=src_exec.code,
                status=src_exec.status,
                stdout=src_exec.stdout,
                stderr=src_exec.stderr,
                error_message=src_exec.error_message,
                execution_time_ms=src_exec.execution_time_ms,
            )
            db.add(new_exec)
            await db.flush()

            # Copy artifacts (reuse same blob URLs)
            for src_art in src_exec.artifacts:
                new_art = Artifact(
                    session_id=new_session.id,
                    code_execution_id=new_exec.id,
                    artifact_type=src_art.artifact_type,
                    filename=src_art.filename,
                    blob_url=src_art.blob_url,
                    file_size=src_art.file_size,
                    mime_type=src_art.mime_type,
                )
                db.add(new_art)

    # 4. Copy uploaded files (reuse same blob URLs)
    src_files = (
        (
            await db.execute(
                select(UploadedFile).where(
                    UploadedFile.session_id == share.session_id,
                    UploadedFile.created_at <= target_msg.created_at,
                )
            )
        )
        .scalars()
        .all()
    )

    for src_file in src_files:
        new_file = UploadedFile(
            session_id=new_session.id,
            filename=src_file.filename,
            original_filename=src_file.original_filename,
            blob_url=src_file.blob_url,
            file_size=src_file.file_size,
            mime_type=src_file.mime_type,
            file_metadata=src_file.file_metadata,
        )
        db.add(new_file)

    await db.commit()
    await db.refresh(new_session)

    logger.info(
        "Forked shared session %s -> new session %s (%d messages, %d files)",
        share.session_id,
        new_session.id,
        len(src_messages),
        len(src_files),
    )

    return ForkResponse(
        project_id=fork_project.id,
        session_id=new_session.id,
        session_name=new_session.name,
        message_count=len(src_messages),
        file_count=len(src_files),
    )


# ── Delete ──────────────────────────────────────────────────────────────────


@router.delete(
    "/shared/{share_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke a share link",
)
async def delete_share_link(
    share_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    share = (
        await db.execute(select(SharedExperiment).where(SharedExperiment.id == share_id))
    ).scalar_one_or_none()
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share link not found")

    await db.delete(share)
    await db.commit()
