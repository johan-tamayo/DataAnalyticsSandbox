"""Message retrieval API endpoints"""

import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Session, Message
from app.models.code_execution import CodeExecution
from app.schemas.message import MessageResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/sessions/{session_id}/messages",
    response_model=List[MessageResponse],
    summary="Get session messages",
    description="Get all messages in a session (chat history) including code executions and artifacts",
)
async def get_session_messages(
    session_id: UUID,
    limit: int = Query(100, ge=1, le=500, description="Maximum number of messages to return"),
    offset: int = Query(0, ge=0, description="Number of messages to skip"),
    db: AsyncSession = Depends(get_db),
) -> List[MessageResponse]:
    """Get all messages in a session"""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .options(selectinload(Message.code_execution).selectinload(CodeExecution.artifacts))
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    messages = result.scalars().all()

    logger.info(f"Retrieved {len(messages)} messages for session {session_id}")
    return [MessageResponse.model_validate(msg) for msg in messages]


@router.get(
    "/messages/{message_id}",
    response_model=MessageResponse,
    summary="Get message by ID",
    description="Get a specific message by its ID",
)
async def get_message(message_id: UUID, db: AsyncSession = Depends(get_db)) -> MessageResponse:
    """Get a specific message by ID"""
    result = await db.execute(
        select(Message)
        .where(Message.id == message_id)
        .options(selectinload(Message.code_execution).selectinload(CodeExecution.artifacts))
    )
    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

    return MessageResponse.model_validate(message)
