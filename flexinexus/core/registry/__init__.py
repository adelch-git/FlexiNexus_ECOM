"""
Adapter Registry - Dynamic plugin system for Gift Genie.

This module enables true plug & play adapter management.
"""

from .adapter_registry import (
    AdapterRegistry,
    AdapterMetadata,
    register_adapter,
    get_registry,
)

__all__ = [
    "AdapterRegistry",
    "AdapterMetadata",
    "register_adapter",
    "get_registry",
]
