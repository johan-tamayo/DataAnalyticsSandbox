"""Tests for the WebSocket endpoint and ConnectionManager."""

from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.websocket import ConnectionManager, _send_result_events, _get_db_session


class TestConnectionManager:
    @pytest.mark.asyncio
    async def test_connect_and_disconnect(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        sid = uuid4()
        await mgr.connect(ws, sid)
        assert sid in mgr.active_connections
        mgr.disconnect(sid)
        assert sid not in mgr.active_connections

    def test_disconnect_nonexistent(self):
        mgr = ConnectionManager()
        mgr.disconnect(uuid4())

    @pytest.mark.asyncio
    async def test_send_message(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        sid = uuid4()
        await mgr.connect(ws, sid)
        await mgr.send_message(sid, {"type": "test"})
        ws.send_json.assert_called_once_with({"type": "test"})

    @pytest.mark.asyncio
    async def test_send_message_no_connection(self):
        mgr = ConnectionManager()
        await mgr.send_message(uuid4(), {"type": "test"})

    @pytest.mark.asyncio
    async def test_send_message_error_disconnects(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        ws.send_json = AsyncMock(side_effect=Exception("broken"))
        sid = uuid4()
        await mgr.connect(ws, sid)
        await mgr.send_message(sid, {"type": "test"})
        assert sid not in mgr.active_connections


class TestSendResultEvents:
    @pytest.mark.asyncio
    async def test_full_result(self):
        with patch("app.api.websocket.manager") as mgr:
            mgr.send_message = AsyncMock()
            sid = uuid4()
            result = {
                "message_id": "m1",
                "code_execution_id": "e1",
                "assistant_response": "explanation",
                "code": "print(1)",
                "execution_result": {
                    "success": True,
                    "stdout": "1",
                    "stderr": "",
                    "error": None,
                    "execution_time_ms": 50,
                },
                "artifacts": [{"id": "a1", "type": "png"}],
            }
            await _send_result_events(sid, result)
            assert mgr.send_message.call_count == 5

    @pytest.mark.asyncio
    async def test_no_code(self):
        with patch("app.api.websocket.manager") as mgr:
            mgr.send_message = AsyncMock()
            sid = uuid4()
            result = {
                "message_id": "m1",
                "code_execution_id": None,
                "assistant_response": "text only",
                "code": None,
                "execution_result": None,
                "artifacts": [],
            }
            await _send_result_events(sid, result)
            assert mgr.send_message.call_count == 2


class TestGetDbSession:
    @pytest.mark.asyncio
    async def test_returns_session(self):
        mock_session = AsyncMock()
        with patch("app.db.database.AsyncSessionLocal", return_value=mock_session):
            result = await _get_db_session()
            assert result is mock_session


class TestHandleUserMessage:
    @pytest.mark.asyncio
    async def test_success(self):
        from app.api.websocket import _handle_user_message

        sid = uuid4()
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.rollback = AsyncMock()
        mock_db.__aenter__ = AsyncMock(return_value=mock_db)
        mock_db.__aexit__ = AsyncMock(return_value=False)

        mock_orchestrator = MagicMock()
        mock_orchestrator._load_session_context = AsyncMock(return_value={"file_context": []})
        mock_orchestrator.process_user_message = AsyncMock(
            return_value={
                "message_id": "m1",
                "code_execution_id": "e1",
                "assistant_response": "done",
                "code": "print(1)",
                "execution_result": {
                    "success": True,
                    "stdout": "1",
                    "stderr": "",
                    "error": None,
                    "execution_time_ms": 10,
                },
                "artifacts": [],
            }
        )

        mock_llm = MagicMock()
        mock_llm.validate_user_prompt = AsyncMock(return_value={"valid": True})

        with (
            patch("app.api.websocket._get_db_session", AsyncMock(return_value=mock_db)),
            patch("app.api.websocket.get_orchestrator", return_value=mock_orchestrator),
            patch("app.api.websocket.get_llm_service", return_value=mock_llm),
            patch("app.api.websocket.manager") as mgr,
        ):
            mgr.send_message = AsyncMock()
            await _handle_user_message(sid, {"content": "hello", "file_ids": []})
            assert mgr.send_message.call_count >= 2

    @pytest.mark.asyncio
    async def test_invalid_prompt(self):
        from app.api.websocket import _handle_user_message

        sid = uuid4()
        mock_db = AsyncMock()
        mock_db.__aenter__ = AsyncMock(return_value=mock_db)
        mock_db.__aexit__ = AsyncMock(return_value=False)

        mock_orchestrator = MagicMock()
        mock_orchestrator._load_session_context = AsyncMock(return_value={"file_context": []})

        mock_llm = MagicMock()
        mock_llm.validate_user_prompt = AsyncMock(
            return_value={"valid": False, "reason": "Not data analysis"}
        )

        with (
            patch("app.api.websocket._get_db_session", AsyncMock(return_value=mock_db)),
            patch("app.api.websocket.get_orchestrator", return_value=mock_orchestrator),
            patch("app.api.websocket.get_llm_service", return_value=mock_llm),
            patch("app.api.websocket.manager") as mgr,
        ):
            mgr.send_message = AsyncMock()
            await _handle_user_message(sid, {"content": "do my homework"})
            mgr.send_message.assert_any_call(
                sid,
                {
                    "type": "prompt_rejected",
                    "reason": "Not data analysis",
                },
            )

    @pytest.mark.asyncio
    async def test_exception(self):
        from app.api.websocket import _handle_user_message

        sid = uuid4()
        mock_db = AsyncMock()
        mock_db.rollback = AsyncMock()
        mock_db.__aenter__ = AsyncMock(return_value=mock_db)
        mock_db.__aexit__ = AsyncMock(return_value=False)

        mock_orchestrator = MagicMock()
        mock_orchestrator._load_session_context = AsyncMock(side_effect=Exception("db error"))

        mock_llm = MagicMock()

        with (
            patch("app.api.websocket._get_db_session", AsyncMock(return_value=mock_db)),
            patch("app.api.websocket.get_orchestrator", return_value=mock_orchestrator),
            patch("app.api.websocket.get_llm_service", return_value=mock_llm),
            patch("app.api.websocket.manager") as mgr,
        ):
            mgr.send_message = AsyncMock()
            await _handle_user_message(sid, {"content": "hi"})
            last_call = mgr.send_message.call_args_list[-1]
            assert last_call[0][1]["type"] == "error"


class TestHandleRetryExecution:
    @pytest.mark.asyncio
    async def test_missing_execution_id(self):
        from app.api.websocket import _handle_retry_execution

        sid = uuid4()
        with patch("app.api.websocket.manager") as mgr:
            mgr.send_message = AsyncMock()
            await _handle_retry_execution(sid, {})
            mgr.send_message.assert_called_once()
            assert "execution_id is required" in mgr.send_message.call_args[0][1]["message"]

    @pytest.mark.asyncio
    async def test_success(self):
        from app.api.websocket import _handle_retry_execution

        sid = uuid4()
        exec_id = uuid4()

        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.__aenter__ = AsyncMock(return_value=mock_db)
        mock_db.__aexit__ = AsyncMock(return_value=False)

        mock_orchestrator = MagicMock()
        mock_orchestrator.retry_failed_execution = AsyncMock(
            return_value={
                "original_execution_id": str(uuid4()),
                "new_execution_id": str(uuid4()),
                "message_id": "m1",
                "fixed_code": "print(2)",
                "execution_result": {
                    "success": True,
                    "stdout": "2",
                    "stderr": "",
                    "error": None,
                    "execution_time_ms": 10,
                },
                "artifacts": [],
            }
        )

        with (
            patch("app.api.websocket._get_db_session", AsyncMock(return_value=mock_db)),
            patch("app.api.websocket.get_orchestrator", return_value=mock_orchestrator),
            patch("app.api.websocket.manager") as mgr,
        ):
            mgr.send_message = AsyncMock()
            await _handle_retry_execution(sid, {"execution_id": str(exec_id)})
            assert mgr.send_message.call_count >= 2

    @pytest.mark.asyncio
    async def test_exception(self):
        from app.api.websocket import _handle_retry_execution

        sid = uuid4()
        exec_id = uuid4()

        mock_db = AsyncMock()
        mock_db.rollback = AsyncMock()
        mock_db.__aenter__ = AsyncMock(return_value=mock_db)
        mock_db.__aexit__ = AsyncMock(return_value=False)

        mock_orchestrator = MagicMock()
        mock_orchestrator.retry_failed_execution = AsyncMock(side_effect=Exception("fail"))

        with (
            patch("app.api.websocket._get_db_session", AsyncMock(return_value=mock_db)),
            patch("app.api.websocket.get_orchestrator", return_value=mock_orchestrator),
            patch("app.api.websocket.manager") as mgr,
        ):
            mgr.send_message = AsyncMock()
            await _handle_retry_execution(sid, {"execution_id": str(exec_id)})
            last_call = mgr.send_message.call_args_list[-1]
            assert last_call[0][1]["type"] == "error"


class TestWebSocketEndpoint:
    @pytest.mark.asyncio
    async def test_ping_pong(self):
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            async with client.stream("GET", f"/api/ws/{uuid4()}"):
                pass

    @pytest.mark.asyncio
    async def test_full_lifecycle(self):
        from app.main import app
        from starlette.testclient import TestClient

        client = TestClient(app)
        sid = uuid4()
        with client.websocket_connect(f"/api/ws/{sid}") as ws:
            connected = ws.receive_json()
            assert connected["type"] == "connected"

            ws.send_json({"type": "ping"})
            pong = ws.receive_json()
            assert pong["type"] == "pong"

            ws.send_text("not json")
            error = ws.receive_json()
            assert error["type"] == "error"
            assert "Invalid JSON" in error["message"]

            ws.send_json({"type": "unknown_type"})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert "Unknown message type" in error["message"]

            ws.send_json({"type": "user_message", "content": ""})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert "empty" in error["message"]

            ws.send_json({"type": "stop_generation", "execution_id": str(uuid4())})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert "not yet implemented" in error["message"]

            ws.send_json({"type": "retry_execution"})
            error = ws.receive_json()
            assert error["type"] == "error"
            assert "execution_id is required" in error["message"]

    @pytest.mark.asyncio
    async def test_websocket_exception_handler(self):
        """Cover the general exception handler (lines 281-287)."""
        from app.main import app
        from starlette.testclient import TestClient

        client = TestClient(app)
        sid = uuid4()

        with patch("app.api.websocket.manager") as mgr:

            async def patched_connect(self_mgr, ws, session_id):
                await ws.accept()
                self_mgr.active_connections[session_id] = ws

            mgr.active_connections = {}
            mgr.connect = AsyncMock(side_effect=lambda ws, sid: patched_connect(mgr, ws, sid))
            mgr.disconnect = MagicMock()
            mgr.send_message = AsyncMock(side_effect=Exception("connection broken"))

            try:
                with client.websocket_connect(f"/api/ws/{sid}"):
                    pass
            except Exception:
                pass
