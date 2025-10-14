"""
Minimal tracing stub for e-commerce adapters.
Provides no-op context manager for spans.
"""

from contextlib import contextmanager
from typing import Any, Dict, Optional


@contextmanager
def create_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    **kwargs
):
    """
    No-op context manager for tracing spans.
    
    This is a stub implementation that does nothing but allows
    imports to succeed.
    
    Args:
        name: Span name
        attributes: Span attributes
        **kwargs: Additional arguments (ignored)
        
    Yields:
        None
    """
    yield None


__all__ = ["create_span"]