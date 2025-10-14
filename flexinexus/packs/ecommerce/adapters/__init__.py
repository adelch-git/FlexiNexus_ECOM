"""
Unified Adapter System - Single entry point for all platform adapters.

Consolidated from flexinexus.core.services.adapters to app.adapters.
Production-ready with registry support, caching, and comprehensive error handling.
"""

from .factory import (
    get_adapter,
    list_available_platforms,
    validate_adapter_configuration,
    clear_adapter_cache,
    get_adapter_info,
)

__all__ = [
    "get_adapter",
    "list_available_platforms",
    "validate_adapter_configuration",
    "clear_adapter_cache",
    "get_adapter_info",
]
