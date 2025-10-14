"""
Domain-specific exception hierarchy for proper error handling.

This module provides a comprehensive exception system that replaces
generic Exception catching with specific, actionable error types.
Production-ready with proper context and recovery strategies.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
import logging

logger = logging.getLogger("app.core.exceptions")


class FlexiNexusError(Exception):
    """Base exception for all FlexiNexus errors."""

    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.context = context or {}
        self.cause = cause

    def __str__(self) -> str:
        context_str = f" [Context: {self.context}]" if self.context else ""
        cause_str = f" [Caused by: {self.cause}]" if self.cause else ""
        return f"{self.message}{context_str}{cause_str}"


# Configuration Errors
class ConfigurationError(FlexiNexusError):
    """Configuration-related errors."""
    pass


class InvalidConfigurationError(ConfigurationError):
    """Invalid configuration values."""
    pass


class MissingConfigurationError(ConfigurationError):
    """Missing required configuration."""
    pass


# Platform/Adapter Errors
class PlatformError(FlexiNexusError):
    """Platform adapter errors."""
    pass


class AdapterError(PlatformError):
    """Adapter-specific errors."""
    pass


class AuthenticationError(PlatformError):
    """Authentication failures."""
    pass


class RateLimitError(PlatformError):
    """Rate limiting errors."""
    pass


class APIError(PlatformError):
    """External API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None,
                 response_body: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.status_code = status_code
        self.response_body = response_body


# Ontology Errors
class OntologyError(FlexiNexusError):
    """Ontology-related errors."""
    pass


class OntologyGenerationError(OntologyError):
    """Ontology generation failures."""
    pass


class OntologyValidationError(OntologyError):
    """Ontology validation failures."""
    pass


class ConceptMappingError(OntologyError):
    """Concept mapping failures."""
    pass


# Data Processing Errors
class DataProcessingError(FlexiNexusError):
    """Data processing errors."""
    pass


class ValidationError(DataProcessingError):
    """Data validation errors."""
    pass


class TransformationError(DataProcessingError):
    """Data transformation errors."""
    pass


class SerializationError(DataProcessingError):
    """Serialization/deserialization errors."""
    pass


# Cache Errors
class CacheError(FlexiNexusError):
    """Cache-related errors."""
    pass


class CacheConnectionError(CacheError):
    """Cache connection failures."""
    pass


class CacheTimeoutError(CacheError):
    """Cache operation timeouts."""
    pass


# Storage Errors
class StorageError(FlexiNexusError):
    """Storage-related errors."""
    pass


class FileSystemError(StorageError):
    """File system operation errors."""
    pass


class DatabaseError(StorageError):
    """Database operation errors."""
    pass


# Security Errors
class SecurityError(FlexiNexusError):
    """Security-related errors."""
    pass


class InvalidInputError(SecurityError):
    """Invalid/malicious input detected."""
    pass


class PathTraversalError(SecurityError):
    """Path traversal attack detected."""
    pass


class RateLimitExceededError(SecurityError):
    """Rate limit exceeded."""
    pass


# ML/AI Errors
class MLError(FlexiNexusError):
    """Machine learning errors."""
    pass


class ModelError(MLError):
    """Model loading/inference errors."""
    pass


class LLMError(MLError):
    """LLM service errors."""
    pass


class EmbeddingError(MLError):
    """Embedding generation errors."""
    pass


# Business Logic Errors
class BusinessLogicError(FlexiNexusError):
    """Business logic errors."""
    pass


class InvalidStateError(BusinessLogicError):
    """Invalid application state."""
    pass


class ResourceNotFoundError(BusinessLogicError):
    """Requested resource not found."""
    pass


class ConflictError(BusinessLogicError):
    """Resource conflict."""
    pass


# Scheduler Errors
class SchedulerError(FlexiNexusError):
    """Scheduler-related errors."""
    pass


class JobExecutionError(SchedulerError):
    """Job execution failures."""
    pass


class JobConfigurationError(SchedulerError):
    """Job configuration errors."""
    pass


# Error Context Builders
def build_error_context(operation: str, **kwargs) -> Dict[str, Any]:
    """Build standardized error context."""
    return {
        "operation": operation,
        "timestamp": __import__("datetime").datetime.now().isoformat(),
        **kwargs
    }


def wrap_external_error(func_name: str, original_error: Exception, **context) -> FlexiNexusError:
    """Wrap external exceptions with proper context."""
    error_context = build_error_context(func_name, **context)

    # Map common external errors to domain errors
    if isinstance(original_error, ConnectionError):
        return CacheConnectionError(
            f"Connection failed in {func_name}",
            context=error_context,
            cause=original_error
        )
    elif isinstance(original_error, TimeoutError):
        return CacheTimeoutError(
            f"Timeout in {func_name}",
            context=error_context,
            cause=original_error
        )
    elif isinstance(original_error, FileNotFoundError):
        return FileSystemError(
            f"File not found in {func_name}",
            context=error_context,
            cause=original_error
        )
    elif "authentication" in str(original_error).lower():
        return AuthenticationError(
            f"Authentication failed in {func_name}",
            context=error_context,
            cause=original_error
        )
    elif "rate limit" in str(original_error).lower():
        return RateLimitError(
            f"Rate limit exceeded in {func_name}",
            context=error_context,
            cause=original_error
        )
    else:
        # Generic wrapper for unknown errors
        return FlexiNexusError(
            f"External error in {func_name}: {original_error}",
            context=error_context,
            cause=original_error
        )


# Error Recovery Strategies
class ErrorRecoveryStrategy:
    """Base class for error recovery strategies."""

    def can_recover(self, error: FlexiNexusError) -> bool:
        """Check if this strategy can recover from the error."""
        return False

    def recover(self, error: FlexiNexusError) -> Any:
        """Attempt to recover from the error."""
        raise NotImplementedError


class RetryStrategy(ErrorRecoveryStrategy):
    """Retry strategy for transient errors."""

    def __init__(self, max_retries: int = 3, backoff_factor: float = 1.5):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor

    def can_recover(self, error: FlexiNexusError) -> bool:
        """Check if error is retryable."""
        retryable_types = (
            CacheTimeoutError,
            CacheConnectionError,
            APIError,
            RateLimitError
        )
        return isinstance(error, retryable_types)


class FallbackStrategy(ErrorRecoveryStrategy):
    """Fallback strategy with alternative implementations."""

    def __init__(self, fallback_func=None):
        self.fallback_func = fallback_func

    def can_recover(self, error: FlexiNexusError) -> bool:
        """Check if fallback is available."""
        return self.fallback_func is not None


# Error Handler Decorator
def handle_errors(
    operation_name: str,
    recovery_strategies: Optional[list[ErrorRecoveryStrategy]] = None,
    log_errors: bool = True
):
    """Decorator for consistent error handling."""

    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except FlexiNexusError:
                # Already a domain error, re-raise
                raise
            except Exception as e:
                # Wrap external error
                domain_error = wrap_external_error(operation_name, e, args=args, kwargs=kwargs)

                if log_errors:
                    logger.error(f"Error in {operation_name}: {domain_error}")

                # Try recovery strategies
                if recovery_strategies:
                    for strategy in recovery_strategies:
                        if strategy.can_recover(domain_error):
                            try:
                                return strategy.recover(domain_error)
                            except Exception as recovery_error:
                                logger.warning(f"Recovery failed for {operation_name}: {recovery_error}")

                raise domain_error

        return wrapper
    return decorator


__all__ = [
    # Base
    "FlexiNexusError",

    # Configuration
    "ConfigurationError",
    "InvalidConfigurationError",
    "MissingConfigurationError",

    # Platform/Adapter
    "PlatformError",
    "AdapterError",
    "AuthenticationError",
    "RateLimitError",
    "APIError",

    # Ontology
    "OntologyError",
    "OntologyGenerationError",
    "OntologyValidationError",
    "ConceptMappingError",

    # Data Processing
    "DataProcessingError",
    "ValidationError",
    "TransformationError",
    "SerializationError",

    # Cache
    "CacheError",
    "CacheConnectionError",
    "CacheTimeoutError",

    # Storage
    "StorageError",
    "FileSystemError",
    "DatabaseError",

    # Security
    "SecurityError",
    "InvalidInputError",
    "PathTraversalError",
    "RateLimitExceededError",

    # ML/AI
    "MLError",
    "ModelError",
    "LLMError",
    "EmbeddingError",

    # Business Logic
    "BusinessLogicError",
    "InvalidStateError",
    "ResourceNotFoundError",
    "ConflictError",

    # Scheduler
    "SchedulerError",
    "JobExecutionError",
    "JobConfigurationError",

    # Utilities
    "build_error_context",
    "wrap_external_error",
    "handle_errors",
    "ErrorRecoveryStrategy",
    "RetryStrategy",
    "FallbackStrategy"
]