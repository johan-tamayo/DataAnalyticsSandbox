"""WebSocket endpoint for real-time chat"""

import json
import logging
from typing import Dict, Any
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.orchestrator import get_orchestrator
from app.services.llm import get_llm_service

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    """Manage WebSocket connections"""

    def __init__(self):
        self.active_connections: Dict[UUID, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: UUID):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected for session {session_id}")

    def disconnect(self, session_id: UUID):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected for session {session_id}")

    async def send_message(self, session_id: UUID, message: Dict[str, Any]):
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to session {session_id}: {str(e)}")
                self.disconnect(session_id)


manager = ConnectionManager()


async def _send_result_events(
    session_id: UUID,
    result: Dict[str, Any],
    execution_id_key: str = "code_execution_id",
) -> None:
    """Send the standard sequence of result events to the client.

    Extracts and sends: assistant_message_complete, code_generated,
    execution_status, artifact_created, and done.
    """
    message_id = result.get("message_id")
    execution_id = result.get(execution_id_key)

    await manager.send_message(
        session_id,
        {
            "type": "assistant_message_complete",
            "content": result.get("assistant_response") or result.get("fixed_code_message", ""),
            "message_id": message_id,
        },
    )

    code = result.get("code") or result.get("fixed_code")
    if code:
        await manager.send_message(
            session_id,
            {
                "type": "code_generated",
                "code": code,
                "execution_id": execution_id,
                "message_id": message_id,
            },
        )

    if result.get("execution_result"):
        exec_result = result["execution_result"]
        await manager.send_message(
            session_id,
            {
                "type": "execution_status",
                "status": "success" if exec_result["success"] else "failed",
                "execution_id": execution_id,
                "message_id": message_id,
                "stdout": exec_result.get("stdout"),
                "stderr": exec_result.get("stderr"),
                "error": exec_result.get("error"),
                "execution_time_ms": exec_result.get("execution_time_ms"),
            },
        )

    for artifact in result.get("artifacts", []):
        await manager.send_message(
            session_id,
            {
                "type": "artifact_created",
                "artifact": artifact,
                "message_id": message_id,
                "execution_id": execution_id,
            },
        )

    await manager.send_message(session_id, {"type": "done"})


async def _get_db_session():
    """Lazily import and return an async DB session context manager."""
    from app.db.database import AsyncSessionLocal

    return AsyncSessionLocal()


async def _handle_user_message(session_id: UUID, message: Dict[str, Any]):
    """Handle a user_message from the client."""
    content = message.get("content", "").strip()

    if not content:
        await manager.send_message(
            session_id, {"type": "error", "message": "Message content cannot be empty"}
        )
        return

    file_ids = message.get("file_ids") or []

    async with await _get_db_session() as db:
        try:
            orchestrator = get_orchestrator()
            llm_service = get_llm_service()

            session_context = await orchestrator._load_session_context(
                db, session_id, file_ids=file_ids if file_ids else None
            )
            file_context = session_context["file_context"]

            validation = await llm_service.validate_user_prompt(content, file_context)
            if not validation.get("valid", True):
                await manager.send_message(
                    session_id,
                    {
                        "type": "prompt_rejected",
                        "reason": validation.get(
                            "reason", "This request is not related to data analysis."
                        ),
                    },
                )
                return

            await manager.send_message(session_id, {"type": "assistant_message_start"})

            result = await orchestrator.process_user_message(
                db=db,
                session_id=session_id,
                user_message=content,
                file_ids=file_ids if file_ids else None,
            )

            await db.commit()
            await _send_result_events(session_id, result, "code_execution_id")

        except Exception as e:
            logger.error(f"Error processing user message: {str(e)}", exc_info=True)
            await db.rollback()
            await manager.send_message(
                session_id,
                {"type": "error", "message": f"Error processing message: {str(e)}"},
            )


async def _handle_retry_execution(session_id: UUID, message: Dict[str, Any]):
    """Handle retry_execution request from the client."""
    execution_id = message.get("execution_id")
    if not execution_id:
        await manager.send_message(
            session_id, {"type": "error", "message": "execution_id is required for retry"}
        )
        return

    async with await _get_db_session() as db:
        try:
            orchestrator = get_orchestrator()

            await manager.send_message(session_id, {"type": "assistant_message_start"})

            result = await orchestrator.retry_failed_execution(
                db=db,
                code_execution_id=UUID(execution_id),
            )

            await db.commit()

            # Normalize retry result to match the _send_result_events contract
            result["assistant_response"] = (
                f"I've fixed the error. Here's the corrected code:"
                f"\n\n```python\n{result['fixed_code']}\n```"
            )
            result["code"] = result["fixed_code"]
            await _send_result_events(session_id, result, "new_execution_id")

        except Exception as e:
            logger.error(f"Error retrying execution: {str(e)}", exc_info=True)
            await db.rollback()
            await manager.send_message(
                session_id,
                {"type": "error", "message": f"Error retrying execution: {str(e)}"},
            )


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
):
    """
    WebSocket endpoint for real-time chat.

    Client -> Server messages:
        {"type": "user_message", "content": "...", "file_ids": [...]}
        {"type": "retry_execution", "execution_id": "..."}
        {"type": "stop_generation", "execution_id": "..."}
        {"type": "ping"}

    Server -> Client messages:
        {"type": "connected", "session_id": "..."}
        {"type": "assistant_message_start"}
        {"type": "assistant_message_complete", "content": "...", "message_id": "..."}
        {"type": "code_generated", "code": "...", "execution_id": "...", "message_id": "..."}
        {"type": "execution_status", "status": "...", "execution_id": "...", ...}
        {"type": "artifact_created", "artifact": {...}, "message_id": "...", "execution_id": "..."}
        {"type": "prompt_rejected", "reason": "..."}
        {"type": "error", "message": "..."}
        {"type": "done"}
        {"type": "pong"}
    """
    await manager.connect(websocket, session_id)

    try:
        await manager.send_message(session_id, {"type": "connected", "session_id": str(session_id)})

        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
            except json.JSONDecodeError:
                await manager.send_message(
                    session_id, {"type": "error", "message": "Invalid JSON format"}
                )
                continue

            message_type = message.get("type")

            if message_type == "ping":
                await manager.send_message(session_id, {"type": "pong"})

            elif message_type == "user_message":
                await _handle_user_message(session_id, message)

            elif message_type == "retry_execution":
                await _handle_retry_execution(session_id, message)

            elif message_type == "stop_generation":
                execution_id = message.get("execution_id")
                logger.info(f"Stop generation requested for execution {execution_id}")
                await manager.send_message(
                    session_id, {"type": "error", "message": "Stop generation not yet implemented"}
                )

            else:
                await manager.send_message(
                    session_id,
                    {"type": "error", "message": f"Unknown message type: {message_type}"},
                )

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
        manager.disconnect(session_id)

    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {str(e)}")
        manager.disconnect(session_id)
        try:
            await websocket.close(code=1011, reason=str(e))
        except Exception:  # pragma: no cover
            pass
