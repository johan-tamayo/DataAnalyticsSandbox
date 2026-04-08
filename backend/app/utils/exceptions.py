"""Custom exception classes for the DataAnalyticsSandbox backend"""


class AppException(Exception):
    """Base exception for all application errors"""

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class StorageException(AppException):
    """Exception raised for storage-related errors"""

    pass


class SandboxException(AppException):
    """Exception raised for sandbox execution errors"""

    pass


class LLMException(AppException):
    """Exception raised for LLM service errors"""

    pass


class ValidationException(AppException):
    """Exception raised for validation errors"""

    pass


class FileParsingException(AppException):
    """Exception raised for file parsing errors"""

    pass


class DatabaseException(AppException):
    """Exception raised for database errors"""

    pass


class AuthenticationException(AppException):
    """Exception raised for authentication errors"""

    pass


class AuthorizationException(AppException):
    """Exception raised for authorization errors"""

    pass


class NotFoundException(AppException):
    """Exception raised when a resource is not found"""

    pass


class ConflictException(AppException):
    """Exception raised when there's a conflict (e.g., duplicate resource)"""

    pass
