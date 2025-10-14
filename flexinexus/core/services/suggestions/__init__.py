"""
Suggestions V2 - Standalone, Zero Circular Dependencies.

This is a refactored version of the suggestions router that:
- Has ZERO dependencies on app.core (no circular imports)
- Is completely self-contained
- Uses modular architecture (5 modules)
- Is fully testable in isolation

Architecture:
- router.py: FastAPI endpoints (minimal, clean)
- service.py: Business logic (orchestration)
- converters.py: Platform-specific converters
- cache.py: Caching strategies
- metrics.py: Metrics collection

Phase: Day 1 - MVP (Minimum Viable Product)
Status: ✅ Functional, importable, testable
"""

from .router import router

__all__ = ["router"]
