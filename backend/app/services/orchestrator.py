"""Orchestrator service for managing the complete chat flow"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, AsyncIterator
from datetime import datetime
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Session
from app.models.message import Message, MessageRole
from app.models.uploaded_file import UploadedFile
from app.models.code_execution import CodeExecution, ExecutionStatus
from app.models.artifact import Artifact, ArtifactType
from app.services.llm import get_llm_service
from app.services.sandbox import sandbox_service
from app.services.storage import storage_service

logger = logging.getLogger(__name__)


class OrchestrationError(Exception):
    """Base exception for orchestration errors"""
    pass


class OrchestratorService:
    """Service for orchestrating the complete chat analysis flow"""

    def __init__(self):
        """Initialize the orchestrator service"""
        self.llm_service = get_llm_service()
        self.sandbox_service = sandbox_service
        self.storage_service = storage_service

    async def process_user_message(
        self,
        db: AsyncSession,
        session_id: UUID,
        user_message: str,
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Process a user message through the complete analysis flow.
        
        Yields WebSocket events as they occur:
        - assistant_message_start
        - assistant_message_delta (streaming response)
        - assistant_message_complete
        - code_generated
        - execution_status
        - artifact_created
        - execution_complete
        
        Args:
            db: Database session
            session_id: ID of the analysis session
            user_message: User's message/request
            
        Yields:
            Dictionary containing event type and data
        """
        try:
            # Step 1: Load session context
            yield {"type": "status", "message": "Loading session context..."}
            
            session_obj = await self._get_session(db, session_id)
            if not session_obj:
                raise OrchestrationError(f"Session {session_id} not found")
            
            # Step 2: Save user message
            user_msg = Message(
                session_id=session_id,
                role=MessageRole.USER,
                content=user_message
            )
            db.add(user_msg)
            await db.flush()
            
            # Step 3: Get conversation history and file context
            conversation_history = await self._get_conversation_history(db, session_id)
            file_context = await self._get_file_context(db, session_id)
            
            # Step 4: Stream LLM response
            yield {"type": "assistant_message_start"}
            
            full_response = ""
            # Get the async generator for streaming (returns async generator directly)
            response_stream = self.llm_service.generate_code(
                user_message=user_message,
                conversation_history=conversation_history,
                file_context=file_context,
                stream=True
            )
            
            async for delta in response_stream:
                full_response += delta
                yield {
                    "type": "assistant_message_delta",
                    "delta": delta
                }
            
            yield {
                "type": "assistant_message_complete",
                "content": full_response
            }
            
            # Step 5: Save assistant message
            assistant_msg = Message(
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=full_response
            )
            db.add(assistant_msg)
            await db.flush()
            
            # Step 6: Extract and execute code if present
            code = await self.llm_service.extract_code_from_response(full_response)
            
            if code:
                yield {"type": "code_generated", "code": code}
                
                # Create code execution record
                code_exec = CodeExecution(
                    message_id=assistant_msg.id,
                    code=code,
                    status=ExecutionStatus.PENDING
                )
                db.add(code_exec)
                await db.flush()
                
                execution_id = code_exec.id
                
                # Execute code in sandbox
                yield {
                    "type": "execution_status",
                    "status": "running",
                    "execution_id": execution_id
                }
                
                # Update status to running
                code_exec.status = ExecutionStatus.RUNNING
                await db.flush()
                
                try:
                    # Download files for sandbox
                    files_dict = await self._prepare_files_for_sandbox(db, session_id)
                    
                    # Execute code
                    start_time = datetime.utcnow()
                    result = await self.sandbox_service.execute_code_with_files(
                        code=code,
                        files=files_dict
                    )
                    execution_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                    
                    # Update execution record
                    code_exec.stdout = result.get('stdout', '')
                    code_exec.stderr = result.get('stderr', '')
                    code_exec.error_message = result.get('error')
                    code_exec.execution_time_ms = execution_time_ms
                    
                    if result['success']:
                        code_exec.status = ExecutionStatus.SUCCESS
                        
                        # Process artifacts
                        artifacts = result.get('artifacts', [])
                        artifact_records = []
                        
                        for idx, artifact_data in enumerate(artifacts):
                            try:
                                # Decode and upload artifact
                                artifact_bytes = self.sandbox_service.decode_artifact_data(artifact_data)
                                extension = self.sandbox_service.get_artifact_extension(artifact_data)
                                filename = f"artifact_{execution_id}_{idx}.{extension}"
                                
                                upload_result = await self.storage_service.upload_file_from_bytes(
                                    file_bytes=artifact_bytes,
                                    filename=filename,
                                    content_type=artifact_data.get('type', 'application/octet-stream'),
                                    folder=f"sessions/{session_id}/artifacts"
                                )
                                
                                # Determine artifact type
                                artifact_type = self._map_mime_to_artifact_type(
                                    artifact_data.get('type', ''),
                                    extension
                                )
                                
                                # Create artifact record
                                artifact = Artifact(
                                    session_id=session_id,
                                    code_execution_id=execution_id,
                                    artifact_type=artifact_type,
                                    filename=filename,
                                    blob_url=upload_result['url'],
                                    file_size=upload_result['size'],
                                    mime_type=artifact_data.get('type', 'application/octet-stream')
                                )
                                db.add(artifact)
                                await db.flush()
                                
                                artifact_records.append({
                                    "id": artifact.id,
                                    "type": artifact_type.value,
                                    "filename": filename,
                                    "url": upload_result['url'],
                                    "size": upload_result['size']
                                })
                                
                                yield {
                                    "type": "artifact_created",
                                    "artifact": artifact_records[-1]
                                }
                                
                            except Exception as e:
                                logger.error(f"Failed to process artifact {idx}: {str(e)}")
                        
                        yield {
                            "type": "execution_complete",
                            "execution_id": execution_id,
                            "status": "success",
                            "stdout": code_exec.stdout,
                            "stderr": code_exec.stderr,
                            "execution_time_ms": execution_time_ms,
                            "artifacts": artifact_records
                        }
                    else:
                        code_exec.status = ExecutionStatus.FAILED
                        yield {
                            "type": "execution_complete",
                            "execution_id": execution_id,
                            "status": "failed",
                            "error": code_exec.error_message,
                            "stdout": code_exec.stdout,
                            "stderr": code_exec.stderr,
                            "execution_time_ms": execution_time_ms
                        }
                    
                    await db.flush()
                    
                except Exception as e:
                    logger.error(f"Code execution failed: {str(e)}")
                    code_exec.status = ExecutionStatus.FAILED
                    code_exec.error_message = str(e)
                    await db.flush()
                    
                    yield {
                        "type": "execution_complete",
                        "execution_id": execution_id,
                        "status": "failed",
                        "error": str(e)
                    }
            
            # Commit all changes
            await db.commit()
            
            yield {"type": "done"}
            
        except Exception as e:
            logger.error(f"Orchestration error: {str(e)}")
            await db.rollback()
            yield {
                "type": "error",
                "message": str(e)
            }

    async def _get_session(self, db: AsyncSession, session_id: UUID) -> Optional[Session]:
        """Get session by ID"""
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        return result.scalar_one_or_none()

    async def _get_conversation_history(
        self,
        db: AsyncSession,
        session_id: UUID,
        limit: int = 10
    ) -> List[Dict[str, str]]:
        """Get recent conversation history for context"""
        result = await db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        
        # Reverse to get chronological order
        messages = list(reversed(messages))
        
        return [
            {
                "role": msg.role.value,
                "content": msg.content
            }
            for msg in messages
        ]

    async def _get_file_context(
        self,
        db: AsyncSession,
        session_id: UUID
    ) -> List[Dict[str, Any]]:
        """Get uploaded files context for the session"""
        result = await db.execute(
            select(UploadedFile)
            .where(UploadedFile.session_id == session_id)
            .order_by(UploadedFile.created_at)
        )
        files = result.scalars().all()
        
        return [
            {
                "filename": f.filename,
                "original_filename": f.original_filename,
                "mime_type": f.mime_type,
                "file_size": f.file_size,
                "file_metadata": f.file_metadata or {}
            }
            for f in files
        ]

    async def _prepare_files_for_sandbox(
        self,
        db: AsyncSession,
        session_id: UUID
    ) -> Dict[str, bytes]:
        """Download files from blob storage for sandbox execution"""
        result = await db.execute(
            select(UploadedFile)
            .where(UploadedFile.session_id == session_id)
        )
        files = result.scalars().all()
        
        files_dict = {}
        
        for file in files:
            try:
                # Download file from blob storage
                async with self.storage_service.token:
                    import httpx
                    async with httpx.AsyncClient(verify=False) as client:
                        response = await client.get(file.blob_url, timeout=30.0)
                        if response.status_code == 200:
                            files_dict[file.filename] = response.content
                        else:
                            logger.warning(f"Failed to download file {file.filename}: HTTP {response.status_code}")
            except Exception as e:
                logger.error(f"Error downloading file {file.filename}: {str(e)}")
        
        return files_dict

    def _map_mime_to_artifact_type(self, mime_type: str, extension: str) -> ArtifactType:
        """Map MIME type and extension to ArtifactType enum"""
        if mime_type == "image/png" or extension == "png":
            return ArtifactType.PLOT_PNG
        elif mime_type == "image/svg+xml" or extension == "svg":
            return ArtifactType.PLOT_SVG
        elif mime_type == "text/html" or extension == "html":
            return ArtifactType.PLOT_HTML
        elif mime_type == "application/json" or extension == "json":
            return ArtifactType.JSON
        elif extension == "csv":
            return ArtifactType.TABLE_CSV
        else:
            return ArtifactType.OTHER


# Create singleton instance
orchestrator_service = OrchestratorService()
