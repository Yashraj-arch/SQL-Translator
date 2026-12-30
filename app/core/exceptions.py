"""Domain-specific exceptions for SQL Translator."""


class SQLMentorError(Exception):
    """Base exception for all SQL Translator domain errors."""

    status_code: int = 500

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        if status_code is not None:
            self.status_code = status_code
        self.message = message


class SQLParseError(SQLMentorError):
    """Raised when a SQL statement cannot be parsed or is empty/invalid."""

    status_code = 422


class UnsafeQueryError(SQLMentorError):
    """Raised when a query attempts mutating or unsafe operations during analysis."""

    status_code = 400


class DatabaseConnectionError(SQLMentorError):
    """Raised when connecting to or querying the target database fails."""

    status_code = 502


class UnsafeDatabaseURLError(SQLMentorError):
    """Raised when a client-supplied database URL fails scheme or SSRF validation."""

    status_code = 400


class LLMProviderError(SQLMentorError):
    """Raised when the LLM provider is misconfigured or fails to respond."""

    status_code = 503


class VerificationError(SQLMentorError):
    """Raised when rewrite verification fails."""

    status_code = 422
