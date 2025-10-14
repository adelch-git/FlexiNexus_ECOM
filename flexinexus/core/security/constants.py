"""
Security constants and default values.

Provides centralized configuration for security-related settings.
"""

from __future__ import annotations


class RateLimitDefaults:
    """Default rate limit configuration."""
    
    # Ontology operations (computationally expensive)
    ONTOLOGY_GENERATE_LIMIT = 10
    ONTOLOGY_GENERATE_WINDOW = 60  # seconds
    
    # Adapter operations (API calls)
    ADAPTER_CREATE_LIMIT = 5
    ADAPTER_CREATE_WINDOW = 60  # seconds
    
    # Hot reload operations (admin)
    HOT_RELOAD_LIMIT = 20
    HOT_RELOAD_WINDOW = 60  # seconds
    
    # Universal search (public)
    UNIVERSAL_SEARCH_LIMIT = 100
    UNIVERSAL_SEARCH_WINDOW = 60  # seconds
    
    # Admin operations (privileged)
    ADMIN_OPERATIONS_LIMIT = 50
    ADMIN_OPERATIONS_WINDOW = 60  # seconds
    
    # Default fallback
    DEFAULT_LIMIT = 100
    DEFAULT_WINDOW = 60  # seconds


class ValidationConstants:
    """Constants for input validation."""
    
    # Platform name validation
    PLATFORM_NAME_MIN_LENGTH = 1
    PLATFORM_NAME_MAX_LENGTH = 50
    
    # String validation
    STRING_MAX_LENGTH = 1000
    QUERY_MAX_LENGTH = 500
    
    # Version ID format
    VERSION_ID_PATTERN = r'^v\d+$'


class SecurityHeaders:
    """HTTP headers for security."""
    
    RATE_LIMIT_REMAINING = "X-RateLimit-Remaining"
    RATE_LIMIT_LIMIT = "X-RateLimit-Limit"
    RATE_LIMIT_RESET = "X-RateLimit-Reset"
    RETRY_AFTER = "Retry-After"


class SecurityEventTypes:
    """Security event type identifiers."""
    
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    PATH_TRAVERSAL_ATTEMPT = "path_traversal_attempt"
    INVALID_INPUT = "invalid_input"
    ATTACK_ATTEMPT = "attack_attempt"
    ACCESS_DENIED = "access_denied"
    SECURITY_ERROR = "security_error"


__all__ = [
    "RateLimitDefaults",
    "ValidationConstants",
    "SecurityHeaders",
    "SecurityEventTypes",
]
