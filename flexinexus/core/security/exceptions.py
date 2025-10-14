"""
Custom security exceptions.

Provides specific exception types for security-related errors.
"""

from __future__ import annotations


class SecurityError(Exception):
    """Base exception for all security-related errors."""
    
    def __init__(self, message: str, error_code: str = "SECURITY_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(message)
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
        }


class InvalidInputError(SecurityError):
    """Raised when input validation fails."""
    
    def __init__(self, field: str, value: str, reason: str):
        self.field = field
        self.value = value
        self.reason = reason
        message = f"Invalid input for field '{field}': {reason}"
        super().__init__(message, "INVALID_INPUT")
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
            "field": self.field,
            "reason": self.reason,
        }


class PathTraversalError(SecurityError):
    """Raised when path traversal attack is detected."""
    
    def __init__(self, attempted_path: str):
        self.attempted_path = attempted_path
        message = f"Path traversal detected: {attempted_path}"
        super().__init__(message, "PATH_TRAVERSAL")
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": "Path traversal detected",
            # Don't expose attempted_path in response (security)
        }


class RateLimitExceededError(SecurityError):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, limit: int, window: int, retry_after: int):
        self.limit = limit
        self.window = window
        self.retry_after = retry_after
        message = f"Rate limit exceeded: {limit} requests per {window}s"
        super().__init__(message, "RATE_LIMIT_EXCEEDED")
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
            "limit": self.limit,
            "window": self.window,
            "retry_after": self.retry_after,
        }


__all__ = [
    "SecurityError",
    "InvalidInputError",
    "PathTraversalError",
    "RateLimitExceededError",
]
