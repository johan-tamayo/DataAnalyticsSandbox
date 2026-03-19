"""Custom exception classes for AIDO backend"""


class AIDOException(Exception):
    """Base exception for all AIDO errors"""

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class StorageException(AIDOException):
    """Exception raised for storage-related errors"""

    pass


class SandboxException(AIDOException):
    """Exception raised for sandbox execution errors"""

    pass


class LLMException(AIDOException):
    """Exception raised for LLM service errors"""

    pass


class ValidationException(AIDOException):
    """Exception raised for validation errors"""

    pass


class FileParsingException(AIDOException):
    """Exception raised for file parsing errors"""

    pass


class DatabaseException(AIDOException):
    """Exception raised for database errors"""

    pass


class AuthenticationException(AIDOException):
    """Exception raised for authentication errors"""

    pass


class AuthorizationException(AIDOException):
    """Exception raised for authorization errors"""

    pass


class NotFoundException(AIDOException):
    """Exception raised when a resource is not found"""

    pass


class ConflictException(AIDOException):
    """Exception raised when there's a conflict (e.g., duplicate resource)"""

    pass
