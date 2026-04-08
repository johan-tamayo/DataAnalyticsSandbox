"""Tests for the custom exception hierarchy."""

import pytest

from app.utils.exceptions import (
    AppException,
    StorageException,
    SandboxException,
    LLMException,
    ValidationException,
    FileParsingException,
    DatabaseException,
    AuthenticationException,
    AuthorizationException,
    NotFoundException,
    ConflictException,
)


class TestAppException:
    def test_message(self):
        exc = AppException("something went wrong")
        assert exc.message == "something went wrong"
        assert str(exc) == "something went wrong"

    def test_details_default_empty(self):
        exc = AppException("error")
        assert exc.details == {}

    def test_details_preserved(self):
        details = {"field": "name", "code": 422}
        exc = AppException("validation", details=details)
        assert exc.details == details

    def test_is_exception(self):
        exc = AppException("err")
        assert isinstance(exc, Exception)


class TestExceptionHierarchy:
    """All custom exceptions inherit from AppException."""

    @pytest.mark.parametrize(
        "exc_class",
        [
            StorageException,
            SandboxException,
            LLMException,
            ValidationException,
            FileParsingException,
            DatabaseException,
            AuthenticationException,
            AuthorizationException,
            NotFoundException,
            ConflictException,
        ],
    )
    def test_inherits_from_app(self, exc_class):
        exc = exc_class("test error")
        assert isinstance(exc, AppException)
        assert isinstance(exc, Exception)
        assert exc.message == "test error"

    @pytest.mark.parametrize(
        "exc_class",
        [
            StorageException,
            SandboxException,
            LLMException,
            ValidationException,
            FileParsingException,
            DatabaseException,
            AuthenticationException,
            AuthorizationException,
            NotFoundException,
            ConflictException,
        ],
    )
    def test_with_details(self, exc_class):
        exc = exc_class("err", details={"key": "value"})
        assert exc.details == {"key": "value"}

    def test_catchable_as_base(self):
        with pytest.raises(AppException):
            raise StorageException("storage broke")

    def test_catchable_as_specific(self):
        with pytest.raises(NotFoundException):
            raise NotFoundException("not found", details={"id": "123"})
