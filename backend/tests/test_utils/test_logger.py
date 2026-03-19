"""Tests for the logging utilities."""

import json
import logging
import os

from app.utils.logger import (
    JSONFormatter,
    ColoredFormatter,
    setup_logging,
    get_logger,
    LoggerAdapter,
    get_context_logger,
)


class TestJSONFormatter:
    def test_basic_format(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="hello %s",
            args=("world",),
            exc_info=None,
        )
        output = formatter.format(record)
        data = json.loads(output)
        assert data["level"] == "INFO"
        assert data["message"] == "hello world"
        assert data["logger"] == "test"
        assert "timestamp" in data

    def test_with_exception(self):
        formatter = JSONFormatter()
        try:
            raise ValueError("boom")
        except ValueError:
            import sys

            record = logging.LogRecord(
                name="test",
                level=logging.ERROR,
                pathname="test.py",
                lineno=1,
                msg="error",
                args=(),
                exc_info=sys.exc_info(),
            )
        output = formatter.format(record)
        data = json.loads(output)
        assert "exception" in data
        assert "ValueError" in data["exception"]

    def test_with_request_id(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="msg",
            args=(),
            exc_info=None,
        )
        record.request_id = "req-123"
        output = formatter.format(record)
        data = json.loads(output)
        assert data["request_id"] == "req-123"

    def test_with_user_id(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="msg",
            args=(),
            exc_info=None,
        )
        record.user_id = "user-456"
        output = formatter.format(record)
        data = json.loads(output)
        assert data["user_id"] == "user-456"

    def test_with_session_id(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="msg",
            args=(),
            exc_info=None,
        )
        record.session_id = "sess-789"
        output = formatter.format(record)
        data = json.loads(output)
        assert data["session_id"] == "sess-789"

    def test_with_extra_data(self):
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="msg",
            args=(),
            exc_info=None,
        )
        record.extra_data = {"key": "value"}
        output = formatter.format(record)
        data = json.loads(output)
        assert data["extra"] == {"key": "value"}


class TestColoredFormatter:
    def test_format_info(self):
        formatter = ColoredFormatter("%(levelname)s - %(message)s")
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="hello",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        assert "hello" in output
        assert "\033[32m" in output  # green for INFO

    def test_format_error(self):
        formatter = ColoredFormatter("%(levelname)s - %(message)s")
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname="test.py",
            lineno=1,
            msg="bad",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        assert "\033[31m" in output  # red for ERROR

    def test_format_unknown_level(self):
        formatter = ColoredFormatter("%(levelname)s - %(message)s")
        record = logging.LogRecord(
            name="test",
            level=logging.DEBUG,
            pathname="test.py",
            lineno=1,
            msg="debug",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        assert "debug" in output


class TestSetupLogging:
    def test_default(self):
        setup_logging()

    def test_json_logs(self):
        setup_logging(json_logs=True)

    def test_with_log_file(self, tmp_path):
        log_file = str(tmp_path / "test.log")
        setup_logging(log_file=log_file)
        assert os.path.exists(log_file)

    def test_custom_level(self):
        setup_logging(level="DEBUG")


class TestGetLogger:
    def test_returns_logger(self):
        logger = get_logger("test_module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"


class TestLoggerAdapter:
    def test_process_adds_extra(self):
        logger = get_logger("test")
        adapter = LoggerAdapter(logger, {"request_id": "r1"})
        msg, kwargs = adapter.process("hello", {})
        assert kwargs["extra"]["request_id"] == "r1"

    def test_process_merges_extra(self):
        logger = get_logger("test")
        adapter = LoggerAdapter(logger, {"request_id": "r1"})
        msg, kwargs = adapter.process("hello", {"extra": {"user_id": "u1"}})
        assert kwargs["extra"]["request_id"] == "r1"
        assert kwargs["extra"]["user_id"] == "u1"

    def test_process_empty_extra(self):
        logger = get_logger("test")
        adapter = LoggerAdapter(logger, {})
        msg, kwargs = adapter.process("hello", {})
        assert msg == "hello"


class TestGetContextLogger:
    def test_with_all_params(self):
        adapter = get_context_logger(
            "test", request_id="r1", user_id="u1", session_id="s1", custom="val"
        )
        assert isinstance(adapter, LoggerAdapter)
        assert adapter.extra["request_id"] == "r1"
        assert adapter.extra["user_id"] == "u1"
        assert adapter.extra["session_id"] == "s1"
        assert adapter.extra["custom"] == "val"

    def test_with_no_params(self):
        adapter = get_context_logger("test")
        assert isinstance(adapter, LoggerAdapter)
        assert adapter.extra == {}

    def test_partial_params(self):
        adapter = get_context_logger("test", request_id="r1")
        assert adapter.extra == {"request_id": "r1"}
