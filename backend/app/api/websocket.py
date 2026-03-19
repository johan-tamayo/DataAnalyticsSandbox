"""WebSocket endpoint for real-time chat"""

import json
import logging
from typing import Dict, Any
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services.orchestrator import get_orchestrator

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    """Manage WebSocket connections"""

    def __init__(self):
        """Initialize connection manager"""
        self.active_connections: Dict[UUID, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: UUID):
        """Accept and store WebSocket connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected for session {session_id}")

    def disconnect(self, session_id: UUID):
        """Remove WebSocket connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected for session {session_id}")

    async def send_message(self, session_id: UUID, message: Dict[str, Any]):
        """Send JSON message to a specific connection"""
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to session {session_id}: {str(e)}")
                self.disconnect(session_id)


manager = ConnectionManager()


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
):
    """
    WebSocket endpoint for real-time chat.
    
    Client -> Server messages:
        {"type": "user_message", "content": "Plot a histogram of column X"}
        {"type": "stop_generation", "execution_id": "..."}
        {"type": "ping"}
    
    Server -> Client messages:
        {"type": "connected", "session_id": 123}
        {"type": "assistant_message_start"}
        {"type": "assistant_message_delta", "delta": "I'll create..."}
        {"type": "assistant_message_complete", "content": "full response"}
        {"type": "code_generated", "code": "import pandas..."}
        {"type": "execution_status", "status": "running", "execution_id": "..."}
        {"type": "artifact_created", "artifact": {...}}
        {"type": "execution_complete", "execution_id": "...", "status": "success", "artifacts": [...]}
        {"type": "error", "message": "..."}
        {"type": "done"}
        {"type": "pong"}
    """
    # Get database session for this WebSocket connection
    # Note: We create a new db session for each message to avoid connection issues
    await manager.connect(websocket, session_id)
    
    try:
        # Send connection confirmation
        await manager.send_message(session_id, {
            "type": "connected",
            "session_id": session_id
        })
        
        while True:
            # Receive message from client
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
            except json.JSONDecodeError:
                await manager.send_message(session_id, {
                    "type": "error",
                    "message": "Invalid JSON format"
                })
                continue
            
            message_type = message.get("type")
            
            # Handle ping
            if message_type == "ping":
                await manager.send_message(session_id, {"type": "pong"})
                continue
            
            # Handle user message
            if message_type == "user_message":
                content = message.get("content", "").strip()
                
                if not content:
                    await manager.send_message(session_id, {
                        "type": "error",
                        "message": "Message content cannot be empty"
                    })
                    continue
                
                # Create a new database session for this request
                from app.db.database import AsyncSessionLocal
                async with AsyncSessionLocal() as db:
                    try:
                        # Get orchestrator instance
                        orchestrator = get_orchestrator()
                        
                        # Send processing started message
                        await manager.send_message(session_id, {
                            "type": "assistant_message_start"
                        })
                        
                        # Process the message
                        result = await orchestrator.process_user_message(
                            db=db,
                            session_id=session_id,
                            user_message=content
                        )
                        
                        # Commit the transaction
                        await db.commit()
                        
                        # Send code generated event if code was generated
                        if result.get("code"):
                            await manager.send_message(session_id, {
                                "type": "code_generated",
                                "code": result["code"],
                                "execution_id": result.get("code_execution_id")
                            })
                        
                        # Send execution status
                        if result.get("execution_result"):
                            exec_result = result["execution_result"]
                            await manager.send_message(session_id, {
                                "type": "execution_status",
                                "status": "success" if exec_result["success"] else "failed",
                                "execution_id": result.get("code_execution_id"),
                                "stdout": exec_result.get("stdout"),
                                "stderr": exec_result.get("stderr"),
                                "error": exec_result.get("error")
                            })
                        
                        # Send artifacts
                        for artifact in result.get("artifacts", []):
                            await manager.send_message(session_id, {
                                "type": "artifact_created",
                                "artifact": artifact
                            })
                        
                        # Send complete message
                        await manager.send_message(session_id, {
                            "type": "assistant_message_complete",
                            "content": result.get("assistant_response"),
                            "message_id": result.get("assistant_message_id")
                        })
                        
                        # Send done
                        await manager.send_message(session_id, {
                            "type": "done"
                        })
                    
                    except Exception as e:
                        logger.error(f"Error processing user message: {str(e)}")
                        await db.rollback()
                        await manager.send_message(session_id, {
                            "type": "error",
                            "message": f"Error processing message: {str(e)}"
                        })
            
            # Handle stop generation (future feature)
            elif message_type == "stop_generation":
                execution_id = message.get("execution_id")
                logger.info(f"Stop generation requested for execution {execution_id}")
                # TODO: Implement execution cancellation
                await manager.send_message(session_id, {
                    "type": "info",
                    "message": "Stop generation not yet implemented"
                })
            
            else:
                await manager.send_message(session_id, {
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                })
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
        manager.disconnect(session_id)
    
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {str(e)}")
        manager.disconnect(session_id)
        try:
            await websocket.close(code=1011, reason=str(e))
        except:
            pass
