"""Structured exceptions and error codes for WebAgent platform."""

from __future__ import annotations


class WebAgentPlatformError(Exception):
    """Base exception for platform errors with a public-safe error code."""

    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


class ConfigurationError(WebAgentPlatformError):
    def __init__(self, message: str) -> None:
        super().__init__("CONFIG_ERROR", message, retryable=False)


class SessionLimitError(WebAgentPlatformError):
    def __init__(self, message: str) -> None:
        super().__init__("SESSION_LIMIT_REACHED", message, retryable=True)


class SessionNotFoundError(WebAgentPlatformError):
    def __init__(self, session_id: str) -> None:
        super().__init__("SESSION_NOT_FOUND", f"Session '{session_id}' not found.", retryable=False)


class DuplicateSessionError(WebAgentPlatformError):
    def __init__(self, session_id: str) -> None:
        super().__init__("DUPLICATE_SESSION", f"Session '{session_id}' is already running.", retryable=False)


class ValidationError(WebAgentPlatformError):
    def __init__(self, message: str) -> None:
        super().__init__("INVALID_PAYLOAD", message, retryable=False)


class AuthenticationError(WebAgentPlatformError):
    def __init__(self, message: str = "Unauthorized.") -> None:
        super().__init__("UNAUTHORIZED", message, retryable=False)


class HITLTimeoutError(WebAgentPlatformError):
    def __init__(self, message: str = "Human interaction timed out.") -> None:
        super().__init__("HITL_TIMEOUT", message, retryable=False)
