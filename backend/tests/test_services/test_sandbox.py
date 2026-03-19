"""Tests for the SandboxService."""

import asyncio
import base64
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.sandbox import (
    SandboxService,
    SandboxError,
    ExecutionTimeoutError,
)


@pytest.fixture
def sandbox_svc():
    with patch("app.services.sandbox.settings") as ms:
        ms.e2b_api_key = "test-key"
        ms.max_execution_time_seconds = 60
        ms.disable_ssl_verification = True
        svc = SandboxService()
    return svc


@pytest.fixture
def mock_sandbox():
    sb = MagicMock()
    sb.sandbox_id = "sb-123"
    sb.files = MagicMock()
    sb.run_code = MagicMock()
    sb.kill = MagicMock()
    return sb


class TestInit:
    def test_with_key(self, sandbox_svc):
        assert sandbox_svc.api_key == "test-key"

    def test_without_key(self):
        with patch("app.services.sandbox.settings") as ms:
            ms.e2b_api_key = ""
            ms.max_execution_time_seconds = 60
            svc = SandboxService()
        assert svc.api_key == ""


class TestCreateSandbox:
    @pytest.mark.asyncio
    async def test_no_api_key(self):
        with patch("app.services.sandbox.settings") as ms:
            ms.e2b_api_key = ""
            ms.max_execution_time_seconds = 60
            svc = SandboxService()
        with pytest.raises(ValueError, match="E2B API key not configured"):
            await svc.create_sandbox()

    @pytest.mark.asyncio
    async def test_success(self, sandbox_svc):
        mock_sb = MagicMock()
        mock_sb.sandbox_id = "sb-1"
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=mock_sb)
            result = await sandbox_svc.create_sandbox()
        assert result is mock_sb
        assert sandbox_svc._sandbox is mock_sb

    @pytest.mark.asyncio
    async def test_failure(self, sandbox_svc):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=Exception("fail"))
            with pytest.raises(SandboxError, match="Sandbox creation failed"):
                await sandbox_svc.create_sandbox()


class TestUploadFile:
    @pytest.mark.asyncio
    async def test_default_path(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock()
            path = await sandbox_svc.upload_file_to_sandbox(mock_sandbox, b"data", "f.csv")
        assert path == "/home/user/f.csv"

    @pytest.mark.asyncio
    async def test_custom_path(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock()
            path = await sandbox_svc.upload_file_to_sandbox(
                mock_sandbox, b"data", "f.csv", "/tmp/f.csv"
            )
        assert path == "/tmp/f.csv"

    @pytest.mark.asyncio
    async def test_relative_path(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock()
            path = await sandbox_svc.upload_file_to_sandbox(
                mock_sandbox, b"data", "f.csv", "data/f.csv"
            )
        assert path == "/home/user/data/f.csv"

    @pytest.mark.asyncio
    async def test_failure(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=Exception("fail"))
            with pytest.raises(SandboxError, match="File upload failed"):
                await sandbox_svc.upload_file_to_sandbox(mock_sandbox, b"data", "f.csv")


class TestExecuteCode:
    def _make_execution(self, *, stdout=None, stderr=None, results=None, error=None, text=None):
        exe = MagicMock()
        logs = MagicMock()
        logs.stdout = stdout or []
        logs.stderr = stderr or []
        exe.logs = logs
        exe.results = results or []
        exe.error = error
        exe.text = text
        return exe

    @pytest.mark.asyncio
    async def test_success(self, sandbox_svc, mock_sandbox):
        exe = self._make_execution(stdout=["hello"])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "print('hello')")
        assert result["success"] is True
        assert "hello" in result["stdout"]

    @pytest.mark.asyncio
    async def test_with_error(self, sandbox_svc, mock_sandbox):
        error = MagicMock()
        error.value = "NameError: x"
        exe = self._make_execution(error=error)
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "print(x)")
        assert result["success"] is False
        assert "NameError" in result["error"]

    @pytest.mark.asyncio
    async def test_with_stderr(self, sandbox_svc, mock_sandbox):
        exe = self._make_execution(stderr=["Warning: something"])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert "Warning" in result["stderr"]

    @pytest.mark.asyncio
    async def test_with_png_artifact(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = None
        r.png = "base64data"
        r.svg = None
        r.html = None
        r.json = None
        exe = self._make_execution(results=[r])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "plt.show()")
        assert len(result["artifacts"]) == 1
        assert result["artifacts"][0]["format"] == "png"

    @pytest.mark.asyncio
    async def test_with_svg_artifact(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = None
        r.png = None
        r.svg = "<svg></svg>"
        r.html = None
        r.json = None
        exe = self._make_execution(results=[r])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert any(a["format"] == "svg" for a in result["artifacts"])

    @pytest.mark.asyncio
    async def test_with_html_table_artifact(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = None
        r.png = None
        r.svg = None
        r.html = "<table><thead><tr><th>A</th></tr></thead></table>"
        r.json = None
        exe = self._make_execution(results=[r])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert result["artifacts"][0]["format"] == "table_html"

    @pytest.mark.asyncio
    async def test_with_html_non_table(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = None
        r.png = None
        r.svg = None
        r.html = "<div>chart</div>"
        r.json = None
        exe = self._make_execution(results=[r])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert result["artifacts"][0]["format"] == "html"

    @pytest.mark.asyncio
    async def test_with_json_artifact(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = None
        r.png = None
        r.svg = None
        r.html = None
        r.json = {"key": "value"}
        exe = self._make_execution(results=[r])
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert result["artifacts"][0]["format"] == "json"

    @pytest.mark.asyncio
    async def test_with_text_result(self, sandbox_svc, mock_sandbox):
        r = MagicMock()
        r.text = "result text"
        r.png = None
        r.svg = None
        r.html = None
        r.json = None
        exe = self._make_execution(results=[r], text="top-level text")
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert "result text" in result["stdout"]
        assert "top-level text" in result["stdout"]

    @pytest.mark.asyncio
    async def test_timeout(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=asyncio.TimeoutError())
            with pytest.raises(ExecutionTimeoutError):
                await sandbox_svc.execute_code(mock_sandbox, "while True: pass")

    @pytest.mark.asyncio
    async def test_general_failure(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=RuntimeError("kaboom"))
            with pytest.raises(SandboxError, match="Code execution failed"):
                await sandbox_svc.execute_code(mock_sandbox, "code")

    @pytest.mark.asyncio
    async def test_custom_timeout(self, sandbox_svc, mock_sandbox):
        exe = self._make_execution()
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code", timeout=10)
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_error_without_value_attr(self, sandbox_svc, mock_sandbox):
        exe = MagicMock()
        exe.logs = MagicMock()
        exe.logs.stdout = []
        exe.logs.stderr = []
        exe.results = []
        exe.text = None
        raw_error = MagicMock(spec=[])  # no .value attribute
        exe.error = raw_error
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            result = await sandbox_svc.execute_code(mock_sandbox, "code")
        assert result["success"] is False


class TestExtractFile:
    @pytest.mark.asyncio
    async def test_bytes_result(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=b"file data")
            result = await sandbox_svc.extract_file_from_sandbox(mock_sandbox, "/home/user/f.csv")
        assert result == b"file data"

    @pytest.mark.asyncio
    async def test_string_result(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value="string content")
            result = await sandbox_svc.extract_file_from_sandbox(mock_sandbox, "/home/user/f.txt")
        assert result == b"string content"

    @pytest.mark.asyncio
    async def test_failure(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=Exception("nope"))
            with pytest.raises(SandboxError, match="File extraction failed"):
                await sandbox_svc.extract_file_from_sandbox(mock_sandbox, "/f.txt")


class TestListSandboxFiles:
    @pytest.mark.asyncio
    async def test_success(self, sandbox_svc, mock_sandbox):
        exe = MagicMock()
        exe.error = None
        exe.logs = MagicMock()
        exe.logs.stdout = ["file1.csv\nfile2.csv"]
        exe.text = None
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            files = await sandbox_svc.list_sandbox_files(mock_sandbox, "/home/user")
        assert "file1.csv" in files
        assert "file2.csv" in files

    @pytest.mark.asyncio
    async def test_text_fallback(self, sandbox_svc, mock_sandbox):
        exe = MagicMock()
        exe.error = None
        exe.logs = MagicMock()
        exe.logs.stdout = []
        exe.text = "a.txt\nb.txt"
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            files = await sandbox_svc.list_sandbox_files(mock_sandbox)
        assert "a.txt" in files

    @pytest.mark.asyncio
    async def test_error_in_execution(self, sandbox_svc, mock_sandbox):
        exe = MagicMock()
        exe.error = "permission denied"
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(return_value=exe)
            with pytest.raises(SandboxError):
                await sandbox_svc.list_sandbox_files(mock_sandbox)

    @pytest.mark.asyncio
    async def test_exception(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=RuntimeError("x"))
            with pytest.raises(SandboxError, match="File listing failed"):
                await sandbox_svc.list_sandbox_files(mock_sandbox)


class TestCloseSandbox:
    @pytest.mark.asyncio
    async def test_success(self, sandbox_svc, mock_sandbox):
        sandbox_svc._sandbox = mock_sandbox
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock()
            await sandbox_svc.close_sandbox(mock_sandbox)
        assert sandbox_svc._sandbox is None

    @pytest.mark.asyncio
    async def test_different_sandbox(self, sandbox_svc, mock_sandbox):
        sandbox_svc._sandbox = MagicMock()
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock()
            await sandbox_svc.close_sandbox(mock_sandbox)
        assert sandbox_svc._sandbox is not None

    @pytest.mark.asyncio
    async def test_none_sandbox(self, sandbox_svc):
        await sandbox_svc.close_sandbox(None)

    @pytest.mark.asyncio
    async def test_error_swallowed(self, sandbox_svc, mock_sandbox):
        with patch("asyncio.get_running_loop") as mock_loop:
            mock_loop.return_value.run_in_executor = AsyncMock(side_effect=Exception("err"))
            await sandbox_svc.close_sandbox(mock_sandbox)  # should not raise


class TestCollectOutputFiles:
    @pytest.mark.asyncio
    async def test_no_outputs_dir(self, sandbox_svc, mock_sandbox):
        sandbox_svc.list_sandbox_files = AsyncMock(side_effect=SandboxError("no dir"))
        result = await sandbox_svc.collect_output_files(mock_sandbox)
        assert result == []

    @pytest.mark.asyncio
    async def test_with_csv_file(self, sandbox_svc, mock_sandbox):
        sandbox_svc.list_sandbox_files = AsyncMock(return_value=["out.csv"])
        sandbox_svc.extract_file_from_sandbox = AsyncMock(return_value=b"a,b\n1,2")
        result = await sandbox_svc.collect_output_files(mock_sandbox)
        assert len(result) == 1
        assert result[0]["filename"] == "out.csv"

    @pytest.mark.asyncio
    async def test_with_png_file(self, sandbox_svc, mock_sandbox):
        sandbox_svc.list_sandbox_files = AsyncMock(return_value=["img.png"])
        sandbox_svc.extract_file_from_sandbox = AsyncMock(return_value=b"\x89PNG")
        result = await sandbox_svc.collect_output_files(mock_sandbox)
        assert len(result) == 1
        assert result[0]["type"] == "image/png"

    @pytest.mark.asyncio
    async def test_file_extraction_error(self, sandbox_svc, mock_sandbox):
        sandbox_svc.list_sandbox_files = AsyncMock(return_value=["bad.csv"])
        sandbox_svc.extract_file_from_sandbox = AsyncMock(side_effect=Exception("fail"))
        result = await sandbox_svc.collect_output_files(mock_sandbox)
        assert result == []

    @pytest.mark.asyncio
    async def test_file_without_extension(self, sandbox_svc, mock_sandbox):
        sandbox_svc.list_sandbox_files = AsyncMock(return_value=["noext"])
        sandbox_svc.extract_file_from_sandbox = AsyncMock(return_value=b"data")
        result = await sandbox_svc.collect_output_files(mock_sandbox)
        assert len(result) == 1


class TestExecuteCodeWithFiles:
    @pytest.mark.asyncio
    async def test_full_flow(self, sandbox_svc):
        mock_sb = MagicMock()
        sandbox_svc.create_sandbox = AsyncMock(return_value=mock_sb)
        sandbox_svc.upload_file_to_sandbox = AsyncMock()
        sandbox_svc.execute_code = AsyncMock(
            return_value={
                "success": True,
                "stdout": "ok",
                "stderr": "",
                "error": None,
                "results": [],
                "artifacts": [],
                "execution_time": None,
            }
        )
        sandbox_svc.collect_output_files = AsyncMock(return_value=[])
        sandbox_svc.close_sandbox = AsyncMock()

        result = await sandbox_svc.execute_code_with_files(
            "print(1)", files={"data.csv": b"a,b\n1,2"}
        )
        assert result["success"] is True
        sandbox_svc.upload_file_to_sandbox.assert_called_once()
        sandbox_svc.close_sandbox.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_files(self, sandbox_svc):
        mock_sb = MagicMock()
        sandbox_svc.create_sandbox = AsyncMock(return_value=mock_sb)
        sandbox_svc.execute_code = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "results": [],
                "artifacts": [],
                "execution_time": None,
            }
        )
        sandbox_svc.collect_output_files = AsyncMock(return_value=[])
        sandbox_svc.close_sandbox = AsyncMock()

        result = await sandbox_svc.execute_code_with_files("print(1)")
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_with_output_artifacts(self, sandbox_svc):
        mock_sb = MagicMock()
        sandbox_svc.create_sandbox = AsyncMock(return_value=mock_sb)
        sandbox_svc.execute_code = AsyncMock(
            return_value={
                "success": True,
                "stdout": "",
                "stderr": "",
                "error": None,
                "results": [],
                "artifacts": [{"type": "image/png", "data": "x"}],
                "execution_time": None,
            }
        )
        sandbox_svc.collect_output_files = AsyncMock(
            return_value=[
                {"type": "text/csv", "data": "a,b", "format": "csv", "filename": "out.csv"}
            ]
        )
        sandbox_svc.close_sandbox = AsyncMock()

        result = await sandbox_svc.execute_code_with_files("code")
        assert len(result["artifacts"]) == 2

    @pytest.mark.asyncio
    async def test_cleanup_on_error(self, sandbox_svc):
        mock_sb = MagicMock()
        sandbox_svc.create_sandbox = AsyncMock(return_value=mock_sb)
        sandbox_svc.execute_code = AsyncMock(side_effect=Exception("boom"))
        sandbox_svc.close_sandbox = AsyncMock()

        with pytest.raises(Exception):
            await sandbox_svc.execute_code_with_files("bad code")
        sandbox_svc.close_sandbox.assert_called_once()


class TestDecodeArtifactData:
    def test_png_base64(self, sandbox_svc):
        data = base64.b64encode(b"PNG_DATA").decode()
        result = sandbox_svc.decode_artifact_data({"type": "image/png", "data": data})
        assert result == b"PNG_DATA"

    def test_png_invalid_base64(self, sandbox_svc):
        result = sandbox_svc.decode_artifact_data({"type": "image/png", "data": "not-base64!!!"})
        assert isinstance(result, bytes)

    def test_html_string(self, sandbox_svc):
        result = sandbox_svc.decode_artifact_data({"type": "text/html", "data": "<div>hi</div>"})
        assert result == b"<div>hi</div>"

    def test_bytes_data(self, sandbox_svc):
        result = sandbox_svc.decode_artifact_data({"type": "text/html", "data": b"raw"})
        assert result == b"raw"

    def test_empty_data(self, sandbox_svc):
        result = sandbox_svc.decode_artifact_data({})
        assert result == b""


class TestGetArtifactExtension:
    def test_with_format(self, sandbox_svc):
        assert sandbox_svc.get_artifact_extension({"type": "image/png", "format": "png"}) == "png"

    def test_without_format(self, sandbox_svc):
        ext = sandbox_svc.get_artifact_extension({"type": "image/png"})
        assert ext == "png"
