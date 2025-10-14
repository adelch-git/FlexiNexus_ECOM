"""
Input validation and sanitization utilities.

Provides secure validation for user inputs, preventing injection attacks
and ensuring data integrity.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from .exceptions import InvalidInputError, PathTraversalError


# Validation patterns
PLATFORM_NAME_PATTERN = re.compile(r'^[a-z0-9_-]{1,50}$')
VERSION_ID_PATTERN = re.compile(r'^v\d+$')
ALPHANUMERIC_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')

# Dangerous patterns to detect
SQL_INJECTION_PATTERNS = [
    r"(\bunion\b|\bselect\b|\binsert\b|\bdelete\b|\bdrop\b|\bupdate\b)",
    r"(--|\;|\/\*|\*\/)",
]

PATH_TRAVERSAL_PATTERNS = [
    r"\.\.",
    r"\/\.\.",
    r"\.\.",
    r"~",
]


def validate_platform_name(platform: str) -> str:
    """
    Validate platform name.
    
    Platform names must:
    - Be lowercase alphanumeric with hyphens/underscores
    - Be 1-50 characters long
    - Not contain special characters or path separators
    
    Args:
        platform: Platform name to validate
    
    Returns:
        Validated and normalized platform name
    
    Raises:
        InvalidInputError: If validation fails
    
    Examples:
        >>> validate_platform_name("ebay")
        'ebay'
        >>> validate_platform_name("my-platform")
        'my-platform'
        >>> validate_platform_name("../etc/passwd")
        InvalidInputError: Invalid input for field 'platform'
    """
    if not platform:
        raise InvalidInputError("platform", platform, "Platform name is required")
    
    # Check for path traversal attempts FIRST (security priority)
    for pattern in PATH_TRAVERSAL_PATTERNS:
        if re.search(pattern, platform, re.IGNORECASE):
            raise PathTraversalError(platform)
    
    # Convert to lowercase
    platform_lower = platform.lower().strip()
    
    # Check pattern
    if not PLATFORM_NAME_PATTERN.match(platform_lower):
        raise InvalidInputError(
            "platform",
            platform,
            "Platform name must be lowercase alphanumeric with hyphens/underscores (1-50 chars)"
        )
    
    return platform_lower


def validate_version_id(version_id: str) -> str:
    """
    Validate version ID.
    
    Version IDs must match pattern: v1, v2, v3, etc.
    
    Args:
        version_id: Version ID to validate
    
    Returns:
        Validated version ID
    
    Raises:
        InvalidInputError: If validation fails
    
    Examples:
        >>> validate_version_id("v1")
        'v1'
        >>> validate_version_id("v999")
        'v999'
        >>> validate_version_id("invalid")
        InvalidInputError: Invalid version ID format
    """
    if not version_id:
        raise InvalidInputError("version_id", version_id, "Version ID is required")
    
    if not VERSION_ID_PATTERN.match(version_id):
        raise InvalidInputError(
            "version_id",
            version_id,
            "Version ID must match pattern: v1, v2, v3, etc."
        )
    
    return version_id


def sanitize_string(
    value: str,
    max_length: int = 1000,
    allow_special_chars: bool = False
) -> str:
    """
    Sanitize string input.
    
    Removes dangerous characters and limits length.
    
    Args:
        value: String to sanitize
        max_length: Maximum allowed length
        allow_special_chars: Whether to allow special characters
    
    Returns:
        Sanitized string
    
    Raises:
        InvalidInputError: If input is invalid
    """
    if not value:
        return ""
    
    # Trim
    value = value.strip()
    
    # Check length
    if len(value) > max_length:
        raise InvalidInputError(
            "value",
            value[:50] + "...",
            f"String exceeds maximum length of {max_length} characters"
        )
    
    # Check for SQL injection patterns
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            raise InvalidInputError(
                "value",
                value[:50],
                "Potentially dangerous SQL pattern detected"
            )
    
    # Check alphanumeric if special chars not allowed
    if not allow_special_chars and not ALPHANUMERIC_PATTERN.match(value):
        raise InvalidInputError(
            "value",
            value,
            "Only alphanumeric characters, hyphens, and underscores allowed"
        )
    
    return value


def safe_path_join(base: Path, *parts: str) -> Path:
    """
    Safely join paths, preventing directory traversal attacks.
    
    This function ensures that the resulting path is always within
    the base directory, preventing path traversal attacks like:
    - ../../../etc/passwd
    - /etc/passwd
    - ~user/.ssh
    
    Args:
        base: Base directory (must be absolute)
        *parts: Path components to join
    
    Returns:
        Safe path within base directory
    
    Raises:
        PathTraversalError: If path traversal is detected
        ValueError: If base is not absolute
    
    Examples:
        >>> safe_path_join(Path("/data"), "ontology", "ebay")
        Path('/data/ontology/ebay')
        >>> safe_path_join(Path("/data"), "../etc/passwd")
        PathTraversalError: Path traversal detected
    """
    # Ensure base is absolute
    if not base.is_absolute():
        raise ValueError(f"Base path must be absolute: {base}")
    
    # Resolve base (canonical path)
    base_resolved = base.resolve()
    
    # Build result path
    result = base_resolved
    for part in parts:
        # Security: Only use the filename component (no directories)
        # This prevents "../" and absolute paths
        safe_part = Path(part).name
        
        # Additional check: detect suspicious patterns
        if safe_part != part:
            # User tried to pass a path with directories
            raise PathTraversalError(part)
        
        result = result / safe_part
    
    # Resolve and check that result is still under base
    try:
        result_resolved = result.resolve()
        result_resolved.relative_to(base_resolved)
    except ValueError:
        # Path is outside base directory
        raise PathTraversalError(str(parts))
    
    return result_resolved


def validate_query_string(query: str, max_length: int = 500) -> str:
    """
    Validate and sanitize query string for search.
    
    Args:
        query: Search query
        max_length: Maximum query length
    
    Returns:
        Sanitized query
    
    Raises:
        InvalidInputError: If query is invalid
    """
    if not query or not query.strip():
        raise InvalidInputError("query", query, "Query cannot be empty")
    
    query = query.strip()
    
    if len(query) > max_length:
        raise InvalidInputError(
            "query",
            query[:50] + "...",
            f"Query exceeds maximum length of {max_length} characters"
        )
    
    # Check for suspicious patterns (but be more lenient for search)
    dangerous_patterns = [
        r"<script",
        r"javascript:",
        r"onerror=",
        r"onclick=",
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, query, re.IGNORECASE):
            raise InvalidInputError(
                "query",
                query[:50],
                "Potentially dangerous pattern detected in query"
            )
    
    return query


__all__ = [
    "validate_platform_name",
    "validate_version_id",
    "sanitize_string",
    "safe_path_join",
    "validate_query_string",
]
