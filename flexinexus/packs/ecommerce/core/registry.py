"""
Registry stub for e-commerce pack compatibility.
"""

class _StubRegistry:
    """Stub registry that does nothing."""
    
    def __init__(self):
        self._items = {}
    
    def register(self, name, adapter_class, **kwargs):
        """Register adapter (no-op)."""
        self._items[name] = adapter_class
        return True
    
    def get(self, name):
        """Get adapter."""
        return self._items.get(name)


_registry = _StubRegistry()


def get_registry():
    """Get global registry instance."""
    return _registry


__all__ = ["get_registry"]