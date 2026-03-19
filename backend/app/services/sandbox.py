"""E2B sandbox service for secure code execution"""

import asyncio
import logging
import base64
import ssl
import os
from typing import Dict, List, Optional, Any
import warnings

# SSL patches — only applied when settings.disable_ssl_verification is True.
# Importing settings here is safe because config.py has no heavy dependencies.
from app.config import settings as _settings  # noqa: E402

if _settings.disable_ssl_verification:
    os.environ["PYTHONHTTPSVERIFY"] = "0"
    os.environ["CURL_CA_BUNDLE"] = ""
    os.environ["REQUESTS_CA_BUNDLE"] = ""

    warnings.filterwarnings("ignore", message="Unverified HTTPS request")
    import urllib3  # noqa: E402

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    _original_create_default_context = ssl.create_default_context

    def _create_unverified_context(*args, **kwargs):  # pragma: no cover
        context = _original_create_default_context(*args, **kwargs)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context

    ssl.create_default_context = _create_unverified_context
    ssl._create_default_https_context = _create_unverified_context

    import httpx  # noqa: E402

    _original_httpx_client_init = httpx.Client.__init__
    _original_httpx_async_client_init = httpx.AsyncClient.__init__

    def _patched_client_init(self, *args, **kwargs):
        kwargs["verify"] = False
        return _original_httpx_client_init(self, *args, **kwargs)

    def _patched_async_client_init(self, *args, **kwargs):
        kwargs["verify"] = False
        return _original_httpx_async_client_init(self, *args, **kwargs)

    httpx.Client.__init__ = _patched_client_init
    httpx.AsyncClient.__init__ = _patched_async_client_init

# NOW import E2B with all patches active
from e2b_code_interpreter import Sandbox  # noqa: E402
from e2b_code_interpreter.models import Execution  # noqa: E402

from app.config import settings  # noqa: E402
from app.utils.mime import get_mime_from_extension, get_artifact_extension as _get_ext  # noqa: E402

logger = logging.getLogger(__name__)


class SandboxError(Exception):
    """Base exception for sandbox errors"""

    pass


class ExecutionTimeoutError(SandboxError):
    """Raised when code execution exceeds timeout"""

    pass


class SandboxService:
    """Service for executing Python code in isolated E2B sandbox environment"""

    def __init__(self):
        """Initialize the sandbox service"""
        self.api_key = settings.e2b_api_key
        self.max_execution_time = settings.max_execution_time_seconds
        self._sandbox: Optional[Sandbox] = None

        if not self.api_key:
            logger.warning("E2B_API_KEY not configured")

    async def create_sandbox(self) -> Sandbox:
        """
        Create a new E2B sandbox instance with pre-installed packages.

        Returns:
            Sandbox instance

        Raises:
            ValueError: If API key is not configured
            SandboxError: If sandbox creation fails
        """
        if not self.api_key:
            raise ValueError("E2B API key not configured")

        try:
            loop = asyncio.get_running_loop()
            sandbox = await loop.run_in_executor(
                None, lambda: Sandbox(api_key=self.api_key, timeout=self.max_execution_time)
            )

            self._sandbox = sandbox
            sandbox_id = sandbox.sandbox_id if hasattr(sandbox, "sandbox_id") else "unknown"
            logger.info(f"Sandbox created successfully: {sandbox_id}")

            return sandbox

        except Exception as e:
            logger.error(f"Failed to create sandbox: {str(e)}")
            raise SandboxError(f"Sandbox creation failed: {str(e)}")

    async def upload_file_to_sandbox(
        self,
        sandbox: Sandbox,
        file_content: bytes,
        filename: str,
        destination_path: Optional[str] = None,
    ) -> str:
        """
        Upload a file to the sandbox filesystem.

        Args:
            sandbox: The sandbox instance
            file_content: File content as bytes
            filename: Name of the file
            destination_path: Optional destination path in sandbox (defaults to /home/user/)

        Returns:
            Path to the uploaded file in the sandbox

        Raises:
            SandboxError: If upload fails
        """
        try:
            # Default path in E2B sandbox
            if destination_path is None:
                destination_path = f"/home/user/{filename}"
            elif not destination_path.startswith("/"):
                destination_path = f"/home/user/{destination_path}"

            # Write file to sandbox
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None, lambda: sandbox.files.write(destination_path, file_content)
            )

            logger.info(f"File uploaded to sandbox: {destination_path}")
            return destination_path

        except Exception as e:
            logger.error(f"Failed to upload file to sandbox: {str(e)}")
            raise SandboxError(f"File upload failed: {str(e)}")

    async def execute_code(
        self,
        sandbox: Sandbox,
        code: str,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Execute Python code in the sandbox.

        Args:
            sandbox: The sandbox instance
            code: Python code to execute
            timeout: Optional timeout in seconds (uses default if not specified)

        Returns:
            Dictionary containing execution results, stdout, stderr, and artifacts

        Raises:
            ExecutionTimeoutError: If execution exceeds timeout
            SandboxError: If execution fails
        """
        if timeout is None:
            timeout = self.max_execution_time

        try:
            loop = asyncio.get_running_loop()
            execution: Execution = await loop.run_in_executor(
                None, lambda: sandbox.run_code(code, timeout=timeout)
            )

            stdout_output = []
            stderr_output = []
            artifacts = []
            error_message = None

            # Collect stdout/stderr from logs
            if hasattr(execution, "logs") and execution.logs:
                if hasattr(execution.logs, "stdout") and execution.logs.stdout:
                    stdout_output.extend(execution.logs.stdout)
                if hasattr(execution.logs, "stderr") and execution.logs.stderr:
                    stderr_output.extend(execution.logs.stderr)

            # Process execution results
            if hasattr(execution, "results") and execution.results:
                for result in execution.results:
                    if hasattr(result, "text") and result.text:
                        stdout_output.append(result.text)

                    if hasattr(result, "png") and result.png:
                        artifacts.append({"type": "image/png", "data": result.png, "format": "png"})

                    if hasattr(result, "svg") and result.svg:
                        artifacts.append(
                            {"type": "image/svg+xml", "data": result.svg, "format": "svg"}
                        )

                    if hasattr(result, "html") and result.html:
                        is_table = "<table" in result.html and "<thead" in result.html
                        artifacts.append(
                            {
                                "type": "text/html",
                                "data": result.html,
                                "format": "table_html" if is_table else "html",
                            }
                        )

                    if hasattr(result, "json") and result.json:
                        artifacts.append(
                            {"type": "application/json", "data": result.json, "format": "json"}
                        )

            # Check for errors
            if hasattr(execution, "error") and execution.error:
                error_message = (
                    str(execution.error.value)
                    if hasattr(execution.error, "value")
                    else str(execution.error)
                )
                stderr_output.append(error_message)

            # Get text result
            if hasattr(execution, "text") and execution.text:
                stdout_output.append(execution.text)

            # Combine outputs
            stdout_str = "\n".join(str(s) for s in stdout_output if s)
            stderr_str = "\n".join(str(s) for s in stderr_output if s)

            success = error_message is None
            logger.info(
                f"Code execution completed: {'success' if success else 'with errors'}, {len(artifacts)} artifacts"
            )

            return {
                "success": success,
                "stdout": stdout_str,
                "stderr": stderr_str,
                "error": error_message,
                "results": (
                    execution.results if hasattr(execution, "results") and execution.results else []
                ),
                "artifacts": artifacts,
                "execution_time": None,
            }

        except asyncio.TimeoutError:
            raise ExecutionTimeoutError(f"Code execution exceeded timeout of {timeout} seconds")
        except Exception as e:
            logger.error(f"Code execution failed: {str(e)}")
            raise SandboxError(f"Code execution failed: {str(e)}")

    async def extract_file_from_sandbox(
        self,
        sandbox: Sandbox,
        file_path: str,
    ) -> bytes:
        """
        Extract a file from the sandbox filesystem.

        Args:
            sandbox: The sandbox instance
            file_path: Path to the file in the sandbox

        Returns:
            File content as bytes

        Raises:
            SandboxError: If file extraction fails
        """
        try:
            loop = asyncio.get_running_loop()
            file_content = await loop.run_in_executor(None, lambda: sandbox.files.read(file_path))

            logger.info(f"File extracted from sandbox: {file_path}")

            # Convert to bytes if it's a string
            if isinstance(file_content, str):
                return file_content.encode("utf-8")
            return file_content

        except Exception as e:
            logger.error(f"Failed to extract file from sandbox: {str(e)}")
            raise SandboxError(f"File extraction failed: {str(e)}")

    async def list_sandbox_files(
        self,
        sandbox: Sandbox,
        directory: str = "/home/user",
    ) -> List[str]:
        """
        List files in a sandbox directory.

        Args:
            sandbox: The sandbox instance
            directory: Directory path to list

        Returns:
            List of filenames

        Raises:
            SandboxError: If listing fails
        """
        try:
            code = f"import os; print('\\n'.join(os.listdir('{directory}')))"

            loop = asyncio.get_running_loop()
            execution = await loop.run_in_executor(None, lambda: sandbox.run_code(code))

            if hasattr(execution, "error") and execution.error:
                raise SandboxError(f"Failed to list files: {execution.error}")

            raw_output = ""
            if hasattr(execution, "logs") and execution.logs:
                if hasattr(execution.logs, "stdout") and execution.logs.stdout:
                    raw_output = "\n".join(execution.logs.stdout)

            if not raw_output and hasattr(execution, "text") and execution.text:
                raw_output = execution.text

            files = [f.strip() for f in raw_output.strip().split("\n") if f.strip()]

            logger.info(f"Listed {len(files)} files in {directory}")
            return files

        except Exception as e:
            logger.error(f"Failed to list sandbox files: {str(e)}")
            raise SandboxError(f"File listing failed: {str(e)}")

    async def close_sandbox(self, sandbox: Sandbox) -> None:
        """
        Close and cleanup a sandbox instance.

        Args:
            sandbox: The sandbox instance to close
        """
        try:
            if sandbox:
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(None, sandbox.kill)
                logger.info("Sandbox closed successfully")

                if self._sandbox == sandbox:
                    self._sandbox = None

        except Exception as e:
            logger.error(f"Error closing sandbox: {str(e)}")

    async def collect_output_files(self, sandbox: Sandbox) -> List[Dict[str, Any]]:
        """
        Scan /home/user/outputs/ for files saved by the executed code
        and return them as artifact dicts.
        """
        artifacts: List[Dict[str, Any]] = []
        output_dir = "/home/user/outputs"

        try:
            filenames = await self.list_sandbox_files(sandbox, output_dir)
        except SandboxError:
            return artifacts

        for fname in filenames:
            try:
                file_bytes = await self.extract_file_from_sandbox(sandbox, f"{output_dir}/{fname}")
                ext = "." + fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
                mime = get_mime_from_extension(ext)
                fmt = ext.lstrip(".") or "bin"

                if mime == "image/png":
                    data = base64.b64encode(file_bytes).decode("utf-8")
                else:
                    data = file_bytes.decode("utf-8", errors="replace")

                artifacts.append(
                    {
                        "type": mime,
                        "data": data,
                        "format": fmt,
                        "filename": fname,
                    }
                )
                logger.info(f"Collected output file: {fname} ({len(file_bytes)} bytes)")
            except Exception as e:
                logger.warning(f"Failed to collect output file {fname}: {e}")

        return artifacts

    async def execute_code_with_files(
        self,
        code: str,
        files: Optional[Dict[str, bytes]] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Convenience method to create sandbox, upload files, execute code, and cleanup.

        Args:
            code: Python code to execute
            files: Dictionary of filename -> file content (bytes)
            timeout: Optional timeout in seconds

        Returns:
            Execution result dictionary

        Raises:
            SandboxError: If any step fails
        """
        sandbox = None
        try:
            sandbox = await self.create_sandbox()

            if files:
                for filename, content in files.items():
                    await self.upload_file_to_sandbox(sandbox, content, filename)
                logger.info(f"Uploaded {len(files)} files to sandbox")

            result = await self.execute_code(sandbox, code, timeout)

            # Collect any files written to /home/user/outputs/
            output_artifacts = await self.collect_output_files(sandbox)
            if output_artifacts:
                result["artifacts"].extend(output_artifacts)
                logger.info(f"Collected {len(output_artifacts)} file-based artifacts from outputs/")

            return result

        finally:
            if sandbox:
                await self.close_sandbox(sandbox)

    def decode_artifact_data(self, artifact: Dict[str, Any]) -> bytes:
        """
        Decode artifact data from base64 if necessary.

        Args:
            artifact: Artifact dictionary with 'data' and 'type' fields

        Returns:
            Decoded artifact data as bytes
        """
        data = artifact.get("data", "")
        artifact_type = artifact.get("type", "")

        # PNG artifacts are base64 encoded
        if artifact_type == "image/png" and isinstance(data, str):
            try:
                return base64.b64decode(data)
            except Exception as e:
                logger.error(f"Failed to decode base64 artifact: {str(e)}")
                return data.encode("utf-8") if isinstance(data, str) else data

        # SVG and HTML are typically strings
        if isinstance(data, str):
            return data.encode("utf-8")

        return data

    def get_artifact_extension(self, artifact: Dict[str, Any]) -> str:
        """Get file extension for an artifact based on its type."""
        return _get_ext(artifact.get("type", ""), artifact.get("format", ""))


# Create a singleton instance
sandbox_service = SandboxService()
