"""Orchestration service for complete chat flow"""

import logging
from typing import Dict, List, Any, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.session import Session
from app.models.message import Message, MessageRole
from app.models.code_execution import CodeExecution, ExecutionStatus
from app.models.artifact import Artifact, ArtifactType
from app.models.uploaded_file import UploadedFile
from app.services.llm import LLMService, get_llm_service
from app.services.sandbox import SandboxService, sandbox_service as default_sandbox_service
from app.services.storage import StorageService, storage_service as default_storage_service
from app.utils.code_validator import validate_code
from app.utils.mime import map_artifact_type, get_extension_from_mime
from app.config import settings

logger = logging.getLogger(__name__)


class OrchestrationError(Exception):
    """Base exception for orchestration errors"""

    pass


class SessionNotFoundError(OrchestrationError):
    """Raised when session is not found"""

    pass


class Orchestrator:
    """Service for orchestrating the complete chat flow"""

    def __init__(
        self,
        llm_service: Optional[LLMService] = None,
        sandbox_service: Optional[SandboxService] = None,
        storage_service: Optional[StorageService] = None,
    ):
        """
        Initialize the orchestrator with required services.

        Args:
            llm_service: LLM service instance (uses singleton if not provided)
            sandbox_service: Sandbox service instance (uses singleton if not provided)
            storage_service: Storage service instance (uses singleton if not provided)
        """
        self.llm_service = llm_service or get_llm_service()
        self.sandbox_service = sandbox_service or default_sandbox_service
        self.storage_service = storage_service or default_storage_service

    async def process_user_message(
        self,
        db: AsyncSession,
        session_id: UUID,
        user_message: str,
        file_ids: Optional[List[str]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Process a user message through the complete chat flow.

        Flow:
        1. Load session context (uploaded files, previous messages)
        2. Save user message to database
        3. Call LLM service to generate code
        4. Extract code from LLM response
        5. Save assistant message to database
        6. Create code execution record
        7. Execute code in E2B sandbox
        8. Extract artifacts and upload to Vercel Blob
        9. Save artifacts to database
        10. Update code execution status
        11. Return results

        Args:
            db: Database session
            session_id: ID of the session
            user_message: User's message/request
            stream: Whether to stream LLM response (not fully implemented in this version)

        Returns:
            Dictionary containing:
                - user_message_id: ID of the user message
                - assistant_message_id: ID of the assistant message
                - code_execution_id: ID of the code execution
                - code: Generated Python code
                - execution_result: Execution results (stdout, stderr, success)
                - artifacts: List of generated artifacts
                - assistant_response: Full assistant response text

        Raises:
            SessionNotFoundError: If session is not found
            OrchestrationError: If any step fails
        """
        try:
            # Step 1: Load session context
            logger.info(f"Processing user message for session {session_id}")
            session_context = await self._load_session_context(db, session_id, file_ids=file_ids)

            # Step 2: Save user message
            user_msg = await self._save_message(db, session_id, MessageRole.USER, user_message)
            logger.info(f"User message saved: {user_msg.id}")

            # Step 3: Generate code using LLM
            file_context = session_context["file_context"]
            conversation_history = session_context["conversation_history"]

            assistant_response = await self.llm_service.generate_code(
                user_message=user_message,
                conversation_history=conversation_history,
                file_context=file_context,
                stream=False,  # Non-streaming for now
            )

            # Step 4: Extract code from response
            code = self.llm_service.extract_code_from_response(assistant_response)
            if not code:
                # If no code was generated, just save the response as assistant message
                assistant_msg = await self._save_message(
                    db, session_id, MessageRole.ASSISTANT, assistant_response
                )
                logger.info(f"No code generated, assistant message saved: {assistant_msg.id}")

                return {
                    "user_message_id": str(user_msg.id),
                    "assistant_message_id": str(assistant_msg.id),
                    "message_id": str(assistant_msg.id),
                    "code_execution_id": None,
                    "code": None,
                    "execution_result": None,
                    "artifacts": [],
                    "assistant_response": assistant_response,
                }

            logger.info(f"Code extracted from LLM response ({len(code)} chars)")

            # Strip code blocks from explanation so code isn't shown twice
            explanation = self.llm_service.strip_code_blocks(assistant_response)

            # Step 4.5: Validate code for safety
            validation_result = validate_code(code, strict=False)
            if not validation_result["valid"]:
                logger.warning(f"Code validation failed: {validation_result['errors']}")
                error_response = f"{explanation}\n\n**Note:** The generated code has validation errors and cannot be executed: {', '.join(validation_result['errors'])}"
                assistant_msg = await self._save_message(
                    db, session_id, MessageRole.ASSISTANT, error_response
                )

                return {
                    "user_message_id": str(user_msg.id),
                    "assistant_message_id": str(assistant_msg.id),
                    "message_id": str(assistant_msg.id),
                    "code_execution_id": None,
                    "code": code,
                    "execution_result": {
                        "success": False,
                        "stdout": "",
                        "stderr": "",
                        "error": f"Code validation failed: {', '.join(validation_result['errors'])}",
                    },
                    "artifacts": [],
                    "assistant_response": error_response,
                }

            if not validation_result["safe"]:
                logger.warning(f"Code has safety warnings: {validation_result['warnings']}")
                # Log warnings but continue execution (sandbox is isolated)

            # Step 5: Save assistant message (explanation only, code shown separately)
            assistant_msg = await self._save_message(
                db, session_id, MessageRole.ASSISTANT, explanation
            )
            logger.info(f"Assistant message saved: {assistant_msg.id}")

            # Step 6: Create code execution record (PENDING status)
            code_exec = await self._create_code_execution(db, assistant_msg.id, code)
            logger.info(f"Code execution record created: {code_exec.id}")

            # Step 7: Execute code in sandbox
            execution_result = await self._execute_code_in_sandbox(
                db,
                code_exec,
                code,
                session_context["uploaded_files"],
            )
            logger.info(f"Code execution completed: {execution_result['success']}")

            # Step 8 & 9: Process artifacts (upload to Blob and save to database)
            artifacts = await self._process_artifacts(
                db,
                session_id,
                code_exec.id,
                execution_result.get("artifacts", []),
            )
            logger.info(f"Processed {len(artifacts)} artifacts")

            # Step 10: Update execution status
            await self._update_execution_status(
                db,
                code_exec,
                execution_result,
            )
            logger.info(f"Code execution status updated to {code_exec.status}")

            await db.commit()

            return {
                "user_message_id": str(user_msg.id),
                "assistant_message_id": str(assistant_msg.id),
                "message_id": str(assistant_msg.id),
                "code_execution_id": str(code_exec.id),
                "code": code,
                "execution_result": {
                    "success": execution_result["success"],
                    "stdout": execution_result["stdout"],
                    "stderr": execution_result["stderr"],
                    "error": execution_result["error"],
                    "execution_time_ms": execution_result.get("execution_time"),
                },
                "artifacts": [
                    {
                        "id": str(artifact.id),
                        "type": artifact.artifact_type.value,
                        "title": artifact.filename,
                        "content_url": artifact.blob_url,
                        "mime_type": artifact.mime_type,
                    }
                    for artifact in artifacts
                ],
                "assistant_response": explanation,
            }

        except SessionNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error processing user message: {str(e)}", exc_info=True)
            await db.rollback()
            raise OrchestrationError(f"Failed to process message: {str(e)}")

    async def _load_session_context(
        self,
        db: AsyncSession,
        session_id: UUID,
        file_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Load session context including files and conversation history.

        Args:
            db: Database session
            session_id: ID of the session
            file_ids: Optional list of file IDs to limit context to

        Returns:
            Dictionary containing:
                - session: Session object
                - uploaded_files: List of uploaded files with metadata
                - file_context: File context for LLM (metadata formatted)
                - conversation_history: Recent messages in the conversation

        Raises:
            SessionNotFoundError: If session is not found
        """
        # Load session with relationships (include code_execution for history reconstruction)
        stmt = (
            select(Session)
            .where(Session.id == session_id)
            .options(
                selectinload(Session.uploaded_files),
                selectinload(Session.messages).selectinload(Message.code_execution),
            )
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()

        if not session:
            raise SessionNotFoundError(f"Session {session_id} not found")

        # Filter files if file_ids provided, otherwise use all
        target_files = session.uploaded_files
        if file_ids:
            id_set = set(file_ids)
            target_files = [f for f in session.uploaded_files if str(f.id) in id_set]

        # Build file context for LLM -- only expose original_filename
        # so the LLM generates code with the correct sandbox path
        file_context = []
        for file in target_files:
            file_context.append(
                {
                    "filename": file.original_filename,
                    "file_path": f"/home/user/{file.original_filename}",
                    "mime_type": file.mime_type,
                    "file_metadata": file.file_metadata or {},
                }
            )

        # Build conversation history (last 10 messages).
        # For assistant messages that had code generated, reconstruct the
        # full response (explanation + code block) so the LLM sees the
        # correct output pattern and continues to produce code.
        conversation_history = []
        messages = sorted(session.messages, key=lambda m: m.created_at)
        for msg in messages[-settings.max_conversation_history :]:
            content = msg.content
            if msg.role == MessageRole.ASSISTANT and msg.code_execution and msg.code_execution.code:
                content = f"{msg.content}\n\n```python\n{msg.code_execution.code}\n```"
            conversation_history.append(
                {
                    "role": msg.role.value,
                    "content": content,
                }
            )

        logger.info(
            f"Loaded session context: {len(file_context)} files, "
            f"{len(conversation_history)} messages"
        )

        return {
            "session": session,
            "uploaded_files": target_files,
            "file_context": file_context,
            "conversation_history": conversation_history,
        }

    async def _save_message(
        self,
        db: AsyncSession,
        session_id: UUID,
        role: MessageRole,
        content: str,
    ) -> Message:
        """Save a message to the database."""
        message = Message(
            session_id=session_id,
            role=role,
            content=content,
        )
        db.add(message)
        await db.flush()
        return message

    async def _create_code_execution(
        self,
        db: AsyncSession,
        message_id: UUID,
        code: str,
    ) -> CodeExecution:
        """
        Create a code execution record in PENDING status.

        Args:
            db: Database session
            message_id: ID of the assistant message
            code: Python code to execute

        Returns:
            Created CodeExecution object
        """
        code_execution = CodeExecution(
            message_id=message_id,
            code=code,
            status=ExecutionStatus.PENDING,
        )
        db.add(code_execution)
        await db.flush()  # Flush to get the ID
        return code_execution

    async def _execute_code_in_sandbox(
        self,
        db: AsyncSession,
        code_exec: CodeExecution,
        code: str,
        uploaded_files: List[UploadedFile],
    ) -> Dict[str, Any]:
        """
        Execute code in E2B sandbox with uploaded files.

        Args:
            db: Database session
            code_exec: CodeExecution object
            code: Python code to execute
            uploaded_files: List of uploaded files to make available in sandbox

        Returns:
            Execution result dictionary from sandbox service
        """
        # Update status to RUNNING
        code_exec.status = ExecutionStatus.RUNNING
        await db.flush()

        try:
            # Download files from Blob storage and prepare for sandbox
            files_for_sandbox = {}

            if uploaded_files:
                import httpx

                logger.info(
                    f"Downloading {len(uploaded_files)} files from Blob storage for sandbox"
                )

                async with httpx.AsyncClient(
                    verify=not settings.disable_ssl_verification
                ) as client:
                    for file in uploaded_files:
                        try:
                            # Download file from Blob storage
                            response = await client.get(file.blob_url, timeout=30.0)

                            if response.status_code == 200:
                                # Use original filename for sandbox
                                files_for_sandbox[file.original_filename] = response.content
                                logger.info(
                                    f"Downloaded file for sandbox: {file.original_filename} ({len(response.content)} bytes)"
                                )
                            else:
                                logger.warning(
                                    f"Failed to download file {file.original_filename} (HTTP {response.status_code})"
                                )

                        except Exception as e:
                            logger.warning(
                                f"Error downloading file {file.original_filename}: {str(e)}"
                            )
                            # Continue with other files even if one fails

            # Execute code with downloaded files
            execution_result = await self.sandbox_service.execute_code_with_files(
                code=code,
                files=files_for_sandbox if files_for_sandbox else None,
            )

            return execution_result

        except Exception as e:
            logger.error(f"Sandbox execution failed: {str(e)}", exc_info=True)
            # Update status to FAILED
            code_exec.status = ExecutionStatus.FAILED
            code_exec.error_message = str(e)
            await db.flush()

            # Return error result
            return {
                "success": False,
                "stdout": "",
                "stderr": str(e),
                "error": str(e),
                "artifacts": [],
            }

    async def _process_artifacts(
        self,
        db: AsyncSession,
        session_id: UUID,
        code_execution_id: UUID,
        sandbox_artifacts: List[Dict[str, Any]],
    ) -> List[Artifact]:
        """
        Process artifacts: upload to Vercel Blob and save to database.

        Args:
            db: Database session
            session_id: ID of the session
            code_execution_id: ID of the code execution
            sandbox_artifacts: List of artifacts from sandbox execution

        Returns:
            List of created Artifact objects
        """
        created_artifacts = []

        for idx, artifact_data in enumerate(sandbox_artifacts):
            try:
                artifact_type_str = artifact_data.get("type", "")
                artifact_format = artifact_data.get("format", "")

                # Decode artifact data
                artifact_bytes = self.sandbox_service.decode_artifact_data(artifact_data)

                artifact_type = map_artifact_type(artifact_type_str, artifact_format)

                # Use original filename from file-based artifacts, or generate one
                original_filename = artifact_data.get("filename")
                if original_filename:
                    filename = original_filename
                else:
                    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                    extension = get_extension_from_mime(artifact_type_str)
                    if not extension and artifact_format:
                        extension = artifact_format.split("_")[-1]  # "table_html" → "html"
                    extension = extension or "bin"
                    label = "table" if artifact_type == ArtifactType.TABLE_HTML else "artifact"
                    filename = f"{label}_{timestamp}_{idx}.{extension}"

                # Upload to Vercel Blob
                blob_result = await self.storage_service.upload_file_from_bytes(
                    file_bytes=artifact_bytes,
                    filename=filename,
                    content_type=artifact_type_str,
                    folder=f"sessions/{session_id}/artifacts",
                )

                logger.info(f"Artifact uploaded to Blob: {blob_result['url']}")

                # Create artifact record
                artifact = Artifact(
                    session_id=session_id,
                    code_execution_id=code_execution_id,
                    artifact_type=artifact_type,
                    filename=filename,
                    blob_url=blob_result["url"],
                    file_size=blob_result["size"],
                    mime_type=artifact_type_str or "application/octet-stream",
                )

                db.add(artifact)
                created_artifacts.append(artifact)

            except Exception as e:
                logger.error(f"Failed to process artifact {idx}: {str(e)}", exc_info=True)
                # Continue processing other artifacts even if one fails

        if created_artifacts:
            await db.flush()

        return created_artifacts

    async def _update_execution_status(
        self,
        db: AsyncSession,
        code_exec: CodeExecution,
        execution_result: Dict[str, Any],
    ) -> None:
        """
        Update code execution record with results.

        Args:
            db: Database session
            code_exec: CodeExecution object to update
            execution_result: Execution result from sandbox
        """
        if execution_result["success"]:
            code_exec.status = ExecutionStatus.SUCCESS
        else:
            code_exec.status = ExecutionStatus.FAILED
            code_exec.error_message = execution_result.get("error")

        code_exec.stdout = execution_result.get("stdout")
        code_exec.stderr = execution_result.get("stderr")
        code_exec.execution_time_ms = execution_result.get("execution_time")

        await db.flush()

    async def retry_failed_execution(
        self,
        db: AsyncSession,
        code_execution_id: UUID,
        user_feedback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retry a failed code execution with optional user feedback.

        Args:
            db: Database session
            code_execution_id: ID of the failed code execution
            user_feedback: Optional user feedback to help fix the code

        Returns:
            New execution result dictionary

        Raises:
            OrchestrationError: If retry fails
        """
        try:
            # Load the failed execution
            stmt = (
                select(CodeExecution)
                .where(CodeExecution.id == code_execution_id)
                .options(selectinload(CodeExecution.message))
            )
            result = await db.execute(stmt)
            code_exec = result.scalar_one_or_none()

            if not code_exec:
                raise OrchestrationError(f"Code execution {code_execution_id} not found")

            if code_exec.status != ExecutionStatus.FAILED:
                raise OrchestrationError("Can only retry failed executions")

            # Load session context
            session_id = code_exec.message.session_id
            session_context = await self._load_session_context(db, session_id)

            # Generate fixed code using LLM
            error_message = code_exec.error_message or code_exec.stderr or "Unknown error"

            # Get original user request from message history
            user_request = "Fix the code"
            for msg in reversed(session_context["conversation_history"]):
                if msg["role"] == "user":
                    user_request = msg["content"]
                    break

            fixed_code = await self.llm_service.generate_error_fix(
                original_code=code_exec.code,
                error_message=error_message,
                user_request=user_request,
                file_context=session_context["file_context"],
            )

            logger.info(f"Generated fixed code for execution {code_execution_id}")

            # Save new assistant message with fixed code
            assistant_response = (
                f"I've fixed the error. Here's the corrected code:\n\n```python\n{fixed_code}\n```"
            )
            assistant_msg = await self._save_message(
                db, session_id, MessageRole.ASSISTANT, assistant_response
            )

            # Create new code execution
            new_code_exec = await self._create_code_execution(db, assistant_msg.id, fixed_code)

            # Execute the fixed code
            execution_result = await self._execute_code_in_sandbox(
                db,
                new_code_exec,
                fixed_code,
                session_context["uploaded_files"],
            )

            # Process artifacts
            artifacts = await self._process_artifacts(
                db,
                session_id,
                new_code_exec.id,
                execution_result.get("artifacts", []),
            )

            # Update execution status
            await self._update_execution_status(db, new_code_exec, execution_result)

            await db.commit()

            return {
                "original_execution_id": str(code_execution_id),
                "new_execution_id": str(new_code_exec.id),
                "message_id": str(assistant_msg.id),
                "fixed_code": fixed_code,
                "execution_result": {
                    "success": execution_result["success"],
                    "stdout": execution_result["stdout"],
                    "stderr": execution_result["stderr"],
                    "error": execution_result["error"],
                    "execution_time_ms": execution_result.get("execution_time"),
                },
                "artifacts": [
                    {
                        "id": str(artifact.id),
                        "type": artifact.artifact_type.value,
                        "title": artifact.filename,
                        "content_url": artifact.blob_url,
                        "mime_type": artifact.mime_type,
                    }
                    for artifact in artifacts
                ],
            }

        except Exception as e:
            logger.error(f"Error retrying execution: {str(e)}", exc_info=True)
            await db.rollback()
            raise OrchestrationError(f"Failed to retry execution: {str(e)}")

    async def get_session_summary(
        self,
        db: AsyncSession,
        session_id: UUID,
    ) -> Dict[str, Any]:
        """
        Get a summary of a session including statistics and recent activity.

        Args:
            db: Database session
            session_id: ID of the session

        Returns:
            Dictionary containing session summary information

        Raises:
            SessionNotFoundError: If session is not found
        """
        # Load session with all relationships
        stmt = (
            select(Session)
            .where(Session.id == session_id)
            .options(
                selectinload(Session.messages).selectinload(Message.code_execution),
                selectinload(Session.uploaded_files),
                selectinload(Session.artifacts),
            )
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()

        if not session:
            raise SessionNotFoundError(f"Session {session_id} not found")

        # Calculate statistics
        total_messages = len(session.messages)
        total_executions = sum(1 for msg in session.messages if msg.code_execution)
        successful_executions = sum(
            1
            for msg in session.messages
            if msg.code_execution and msg.code_execution.status == ExecutionStatus.SUCCESS
        )
        failed_executions = sum(
            1
            for msg in session.messages
            if msg.code_execution and msg.code_execution.status == ExecutionStatus.FAILED
        )
        total_artifacts = len(session.artifacts)
        total_files = len(session.uploaded_files)

        return {
            "session_id": str(session.id),
            "session_name": session.name,
            "created_at": session.created_at.isoformat(),
            "statistics": {
                "total_messages": total_messages,
                "total_executions": total_executions,
                "successful_executions": successful_executions,
                "failed_executions": failed_executions,
                "total_artifacts": total_artifacts,
                "total_files": total_files,
            },
            "recent_messages": [
                {
                    "id": str(msg.id),
                    "role": msg.role.value,
                    "content": msg.content[:100] + "..." if len(msg.content) > 100 else msg.content,
                    "created_at": msg.created_at.isoformat(),
                }
                for msg in sorted(session.messages, key=lambda m: m.created_at, reverse=True)[:5]
            ],
        }


# Create singleton instance
_orchestrator: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    """Get or create orchestrator singleton"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
