"""Tests for the Orchestrator service."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.orchestrator import (
    Orchestrator,
    OrchestrationError,
    SessionNotFoundError,
    get_orchestrator,
)
from app.models.message import MessageRole
from app.models.code_execution import ExecutionStatus


def _mock_session(sid=None):
    s = MagicMock()
    s.id = sid or uuid4()
    s.name = "Test"
    s.created_at = datetime.now(timezone.utc)
    s.uploaded_files = []
    s.messages = []
    s.artifacts = []
    return s


def _mock_message(role=MessageRole.USER, content="hi", code_execution=None):
    m = MagicMock()
    m.id = uuid4()
    m.role = role
    m.content = content
    m.created_at = datetime.now(timezone.utc)
    m.code_execution = code_execution
    return m


def _mock_code_exec(status=ExecutionStatus.FAILED, code="print(1)"):
    ce = MagicMock()
    ce.id = uuid4()
    ce.code = code
    ce.status = status
    ce.error_message = "NameError"
    ce.stderr = "traceback"
    ce.message = MagicMock()
    ce.message.session_id = uuid4()
    return ce


@pytest.fixture
def orchestrator():
    llm = MagicMock()
    sandbox = MagicMock()
    storage = MagicMock()
    return Orchestrator(llm_service=llm, sandbox_service=sandbox, storage_service=storage)


class TestInit:
    def test_defaults(self):
        with (
            patch("app.services.orchestrator.get_llm_service") as mock_llm,
            patch("app.services.orchestrator.default_sandbox_service"),
            patch("app.services.orchestrator.default_storage_service"),
        ):
            o = Orchestrator()
            assert o.llm_service is mock_llm.return_value

    def test_custom_services(self, orchestrator):
        assert orchestrator.llm_service is not None
        assert orchestrator.sandbox_service is not None
        assert orchestrator.storage_service is not None


class TestLoadSessionContext:
    @pytest.mark.asyncio
    async def test_session_not_found(self, orchestrator):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(SessionNotFoundError):
            await orchestrator._load_session_context(db, uuid4())

    @pytest.mark.asyncio
    async def test_success(self, orchestrator):
        db = AsyncMock()
        session = _mock_session()
        uf = MagicMock()
        uf.id = uuid4()
        uf.original_filename = "data.csv"
        uf.mime_type = "text/csv"
        uf.file_metadata = {"row_count": 10}
        session.uploaded_files = [uf]
        msg = _mock_message()
        session.messages = [msg]

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        ctx = await orchestrator._load_session_context(db, session.id)
        assert len(ctx["file_context"]) == 1
        assert len(ctx["conversation_history"]) == 1

    @pytest.mark.asyncio
    async def test_with_file_ids_filter(self, orchestrator):
        db = AsyncMock()
        session = _mock_session()
        uf1 = MagicMock()
        uf1.id = uuid4()
        uf1.original_filename = "a.csv"
        uf1.mime_type = "text/csv"
        uf1.file_metadata = {}
        uf2 = MagicMock()
        uf2.id = uuid4()
        uf2.original_filename = "b.csv"
        uf2.mime_type = "text/csv"
        uf2.file_metadata = {}
        session.uploaded_files = [uf1, uf2]
        session.messages = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        ctx = await orchestrator._load_session_context(db, session.id, file_ids=[str(uf1.id)])
        assert len(ctx["file_context"]) == 1

    @pytest.mark.asyncio
    async def test_assistant_msg_with_code(self, orchestrator):
        db = AsyncMock()
        session = _mock_session()
        ce = MagicMock()
        ce.code = "print(1)"
        msg = _mock_message(role=MessageRole.ASSISTANT, content="explanation", code_execution=ce)
        session.messages = [msg]
        session.uploaded_files = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        ctx = await orchestrator._load_session_context(db, session.id)
        assert "```python" in ctx["conversation_history"][0]["content"]


class TestSaveMessage:
    @pytest.mark.asyncio
    async def test_saves(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        await orchestrator._save_message(db, uuid4(), MessageRole.USER, "hello")
        db.add.assert_called_once()
        db.flush.assert_called_once()


class TestCreateCodeExecution:
    @pytest.mark.asyncio
    async def test_creates(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        await orchestrator._create_code_execution(db, uuid4(), "print(1)")
        db.add.assert_called_once()


class TestUpdateExecutionStatus:
    @pytest.mark.asyncio
    async def test_success(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        await orchestrator._update_execution_status(
            db,
            ce,
            {"success": True, "stdout": "ok", "stderr": "", "error": None, "execution_time": 100},
        )
        assert ce.status == ExecutionStatus.SUCCESS

    @pytest.mark.asyncio
    async def test_failure(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        await orchestrator._update_execution_status(
            db,
            ce,
            {
                "success": False,
                "stdout": "",
                "stderr": "err",
                "error": "NameError",
                "execution_time": None,
            },
        )
        assert ce.status == ExecutionStatus.FAILED
        assert ce.error_message == "NameError"


class TestExecuteCodeInSandbox:
    @pytest.mark.asyncio
    async def test_success(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "ok",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": None,
            }
        )
        result = await orchestrator._execute_code_in_sandbox(db, ce, "print(1)", [])
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_with_uploaded_files(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        uf = MagicMock()
        uf.original_filename = "data.csv"
        uf.blob_url = "https://blob.example.com/data.csv"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = b"a,b\n1,2"

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_resp)

        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": None,
            }
        )

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await orchestrator._execute_code_in_sandbox(db, ce, "code", [uf])
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_download_failure_continues(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        uf = MagicMock()
        uf.original_filename = "data.csv"
        uf.blob_url = "https://blob.example.com/data.csv"

        mock_resp = MagicMock()
        mock_resp.status_code = 500

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_resp)

        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": None,
            }
        )

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await orchestrator._execute_code_in_sandbox(db, ce, "code", [uf])
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_sandbox_exception(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            side_effect=Exception("sandbox down")
        )
        result = await orchestrator._execute_code_in_sandbox(db, ce, "code", [])
        assert result["success"] is False
        assert ce.status == ExecutionStatus.FAILED

    @pytest.mark.asyncio
    async def test_download_exception_continues(self, orchestrator):
        db = AsyncMock()
        db.flush = AsyncMock()
        ce = MagicMock()
        uf = MagicMock()
        uf.original_filename = "data.csv"
        uf.blob_url = "https://blob.example.com/data.csv"

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(side_effect=Exception("network"))

        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": None,
            }
        )

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await orchestrator._execute_code_in_sandbox(db, ce, "code", [uf])
        assert result["success"] is True


class TestProcessArtifacts:
    @pytest.mark.asyncio
    async def test_empty(self, orchestrator):
        db = AsyncMock()
        result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), [])
        assert result == []

    @pytest.mark.asyncio
    async def test_with_artifact(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        orchestrator.sandbox_service.decode_artifact_data = MagicMock(return_value=b"PNG_DATA")
        orchestrator.storage_service.upload_file_from_bytes = AsyncMock(
            return_value={"url": "https://blob/artifact.png", "size": 100}
        )
        artifacts = [{"type": "image/png", "data": "base64", "format": "png"}]
        result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), artifacts)
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_with_filename(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        orchestrator.sandbox_service.decode_artifact_data = MagicMock(return_value=b"data")
        orchestrator.storage_service.upload_file_from_bytes = AsyncMock(
            return_value={"url": "https://blob/out.csv", "size": 50}
        )
        artifacts = [{"type": "text/csv", "data": "a,b", "format": "csv", "filename": "out.csv"}]
        result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), artifacts)
        assert result[0].filename == "out.csv"

    @pytest.mark.asyncio
    async def test_artifact_processing_error(self, orchestrator):
        db = AsyncMock()
        orchestrator.sandbox_service.decode_artifact_data = MagicMock(side_effect=Exception("fail"))
        artifacts = [{"type": "image/png", "data": "x", "format": "png"}]
        result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), artifacts)
        assert result == []

    @pytest.mark.asyncio
    async def test_format_fallback_extension(self, orchestrator):
        """Cover line 501: extension from artifact_format when MIME lookup returns empty."""
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        orchestrator.sandbox_service.decode_artifact_data = MagicMock(return_value=b"data")
        orchestrator.storage_service.upload_file_from_bytes = AsyncMock(
            return_value={"url": "https://blob/custom.xyz", "size": 50}
        )
        artifacts = [{"type": "application/x-custom", "data": "x", "format": "custom_xyz"}]
        with patch("app.services.orchestrator.get_extension_from_mime", return_value=""):
            result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), artifacts)
        assert len(result) == 1
        assert "xyz" in result[0].filename

    @pytest.mark.asyncio
    async def test_table_html_label(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        orchestrator.sandbox_service.decode_artifact_data = MagicMock(return_value=b"<table>")
        orchestrator.storage_service.upload_file_from_bytes = AsyncMock(
            return_value={"url": "https://blob/t.html", "size": 50}
        )
        artifacts = [{"type": "text/html", "data": "<table>", "format": "table_html"}]
        result = await orchestrator._process_artifacts(db, uuid4(), uuid4(), artifacts)
        assert "table" in result[0].filename


class TestProcessUserMessage:
    @pytest.mark.asyncio
    async def test_no_code_generated(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()
        db.rollback = AsyncMock()

        session = _mock_session()
        session.uploaded_files = []
        session.messages = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        orchestrator.llm_service.generate_code = AsyncMock(
            return_value="Just explanation, no code."
        )
        orchestrator.llm_service.extract_code_from_response = MagicMock(return_value=None)

        result = await orchestrator.process_user_message(db, session.id, "hi")
        assert result["code"] is None
        assert result["code_execution_id"] is None

    @pytest.mark.asyncio
    async def test_invalid_code(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()
        db.rollback = AsyncMock()

        session = _mock_session()
        session.uploaded_files = []
        session.messages = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        orchestrator.llm_service.generate_code = AsyncMock(return_value="```python\ndef foo(:\n```")
        orchestrator.llm_service.extract_code_from_response = MagicMock(return_value="def foo(:")
        orchestrator.llm_service.strip_code_blocks = MagicMock(return_value="explanation")

        result = await orchestrator.process_user_message(db, session.id, "hi")
        assert result["execution_result"]["success"] is False

    @pytest.mark.asyncio
    async def test_full_flow_success(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()
        db.rollback = AsyncMock()

        session = _mock_session()
        session.uploaded_files = []
        session.messages = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        orchestrator.llm_service.generate_code = AsyncMock(
            return_value="Explanation\n```python\nprint(1)\n```"
        )
        orchestrator.llm_service.extract_code_from_response = MagicMock(return_value="print(1)")
        orchestrator.llm_service.strip_code_blocks = MagicMock(return_value="Explanation")

        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "1",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": 50,
            }
        )
        orchestrator.sandbox_service.decode_artifact_data = MagicMock()

        result = await orchestrator.process_user_message(db, session.id, "print 1")
        assert result["code"] == "print(1)"
        assert result["execution_result"]["success"] is True

    @pytest.mark.asyncio
    async def test_session_not_found_propagates(self, orchestrator):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)
        db.rollback = AsyncMock()

        with pytest.raises(SessionNotFoundError):
            await orchestrator.process_user_message(db, uuid4(), "hi")

    @pytest.mark.asyncio
    async def test_general_error_wraps(self, orchestrator):
        db = AsyncMock()
        db.rollback = AsyncMock()
        db.execute = AsyncMock(side_effect=RuntimeError("db exploded"))

        with pytest.raises(OrchestrationError, match="Failed to process message"):
            await orchestrator.process_user_message(db, uuid4(), "hi")

    @pytest.mark.asyncio
    async def test_unsafe_code_continues(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()

        session = _mock_session()
        session.uploaded_files = []
        session.messages = []

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        orchestrator.llm_service.generate_code = AsyncMock(
            return_value="```python\nimport os\nos.listdir('.')\n```"
        )
        orchestrator.llm_service.extract_code_from_response = MagicMock(
            return_value="import os\nos.listdir('.')"
        )
        orchestrator.llm_service.strip_code_blocks = MagicMock(return_value="listing")

        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": None,
            }
        )

        result = await orchestrator.process_user_message(db, session.id, "list files")
        assert result["code"] is not None


class TestRetryFailedExecution:
    @pytest.mark.asyncio
    async def test_not_found(self, orchestrator):
        db = AsyncMock()
        db.rollback = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(OrchestrationError, match="Failed to retry"):
            await orchestrator.retry_failed_execution(db, uuid4())

    @pytest.mark.asyncio
    async def test_not_failed_status(self, orchestrator):
        db = AsyncMock()
        db.rollback = AsyncMock()
        ce = _mock_code_exec(status=ExecutionStatus.SUCCESS)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = ce
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(OrchestrationError, match="Failed to retry"):
            await orchestrator.retry_failed_execution(db, ce.id)

    @pytest.mark.asyncio
    async def test_success(self, orchestrator):
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()
        db.rollback = AsyncMock()

        ce = _mock_code_exec()
        session = _mock_session(ce.message.session_id)
        session.uploaded_files = []
        session.messages = [_mock_message(role=MessageRole.USER, content="original request")]

        call_count = [0]

        def mock_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = ce
            else:
                r.scalar_one_or_none.return_value = session
            return r

        db.execute = AsyncMock(side_effect=mock_execute)

        orchestrator.llm_service.generate_error_fix = AsyncMock(return_value="print('fixed')")
        orchestrator.sandbox_service.execute_code_with_files = AsyncMock(
            return_value={
                "success": True,
                "stdout": "ok",
                "stderr": "",
                "error": None,
                "artifacts": [],
                "execution_time": 10,
            }
        )

        result = await orchestrator.retry_failed_execution(db, ce.id)
        assert result["fixed_code"] == "print('fixed')"


class TestGetSessionSummary:
    @pytest.mark.asyncio
    async def test_not_found(self, orchestrator):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(SessionNotFoundError):
            await orchestrator.get_session_summary(db, uuid4())

    @pytest.mark.asyncio
    async def test_success(self, orchestrator):
        db = AsyncMock()
        session = _mock_session()
        ce_success = MagicMock()
        ce_success.status = ExecutionStatus.SUCCESS
        ce_fail = MagicMock()
        ce_fail.status = ExecutionStatus.FAILED
        msg1 = _mock_message(role=MessageRole.USER)
        msg1.code_execution = None
        msg2 = _mock_message(role=MessageRole.ASSISTANT)
        msg2.code_execution = ce_success
        msg3 = _mock_message(role=MessageRole.ASSISTANT)
        msg3.code_execution = ce_fail
        session.messages = [msg1, msg2, msg3]
        session.artifacts = [MagicMock(), MagicMock()]
        session.uploaded_files = [MagicMock()]

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = session
        db.execute = AsyncMock(return_value=mock_result)

        summary = await orchestrator.get_session_summary(db, session.id)
        assert summary["statistics"]["total_messages"] == 3
        assert summary["statistics"]["successful_executions"] == 1
        assert summary["statistics"]["failed_executions"] == 1
        assert summary["statistics"]["total_artifacts"] == 2
        assert summary["statistics"]["total_files"] == 1


class TestSingleton:
    def test_get_orchestrator(self):
        with patch("app.services.orchestrator._orchestrator", None):
            with (
                patch("app.services.orchestrator.get_llm_service"),
                patch("app.services.orchestrator.default_sandbox_service"),
                patch("app.services.orchestrator.default_storage_service"),
            ):
                o = get_orchestrator()
                assert isinstance(o, Orchestrator)
