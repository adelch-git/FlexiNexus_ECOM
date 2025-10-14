"""
Import Helper - Lazy import utilities to avoid circular dependencies.

This module provides utilities for lazy imports and dependency injection
to work around circular import issues in the codebase.

Usage:
    Instead of:
        from flexinexus.core.core.reliability import RateLimiter

    Use:
        from flexinexus.core.utils.import_helper import lazy_import
        RateLimiter = lazy_import('app.core.reliability', 'RateLimiter')
"""

from __future__ import annotations

import importlib
import logging
from typing import Any, Callable, Optional, TypeVar

logger = logging.getLogger("app.utils.import_helper")

T = TypeVar('T')


def lazy_import(module_name: str, attribute: str) -> Any:
    """
    Lazily import an attribute from a module.

    This delays the import until the attribute is actually accessed,
    avoiding circular dependency issues at module load time.

    Args:
        module_name: Full module path (e.g., 'app.core.reliability')
        attribute: Attribute to import (e.g., 'RateLimiter')

    Returns:
        The imported attribute

    Example:
        >>> RateLimiter = lazy_import('app.core.reliability', 'RateLimiter')
        >>> limiter = RateLimiter()  # Import happens here, not at module load
    """
    class LazyImport:
        def __init__(self):
            self._module = None
            self._attribute = None

        def __call__(self, *args, **kwargs):
            return self._get_attribute()(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self._get_attribute(), name)

        def _get_attribute(self):
            if self._attribute is None:
                try:
                    self._module = importlib.import_module(module_name)
                    self._attribute = getattr(self._module, attribute)
                except (ImportError, AttributeError) as e:
                    logger.error(f"Failed to lazy import {module_name}.{attribute}: {e}")
                    raise
            return self._attribute

    return LazyImport()


def optional_import(module_name: str, attribute: str, default: Any = None) -> Any:
    """
    Import an attribute, returning default if import fails.

    Useful for optional dependencies that may not be available.

    Args:
        module_name: Full module path
        attribute: Attribute to import
        default: Value to return if import fails

    Returns:
        The imported attribute or default value
    """
    try:
        module = importlib.import_module(module_name)
        return getattr(module, attribute, default)
    except (ImportError, AttributeError) as e:
        logger.debug(f"Optional import {module_name}.{attribute} not available: {e}")
        return default


def try_import(module_name: str) -> Optional[Any]:
    """
    Try to import a module, returning None if it fails.

    Args:
        module_name: Full module path

    Returns:
        The imported module or None
    """
    try:
        return importlib.import_module(module_name)
    except ImportError as e:
        logger.debug(f"Module {module_name} not available: {e}")
        return None


def import_from_string(import_path: str) -> Any:
    """
    Import an object from a string path.

    Args:
        import_path: Path like 'app.services.llm_client.LLMClient'

    Returns:
        The imported object

    Raises:
        ImportError: If import fails
    """
    parts = import_path.split('.')
    module_path = '.'.join(parts[:-1])
    attribute_name = parts[-1]

    module = importlib.import_module(module_path)
    return getattr(module, attribute_name)


__all__ = [
    "lazy_import",
    "optional_import",
    "try_import",
    "import_from_string",
]
