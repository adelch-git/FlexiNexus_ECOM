"""
FlexiNexus Routers - FastAPI route handlers using Core services.

All routers in this package use FlexiNexus Core architecture:
- No legacy dependencies
- Clean imports from flexinexus.*
- Proper separation of concerns
- Production-ready observability

Available Routers (Migration Status):
✅ cognitive_mesh: Complete discovery → mapping → generation pipeline (Phase 2.1)
✅ universal: Universal search and entity detection (Phase 2.2)
✅ zero_config: One-shot API integration (Phase 2.3)
✅ suggestions: AI-powered gift recommendations (Phase 2.4 - COMPLETE!)

🎉 ALL 4 ROUTERS MIGRATED! Phase 2 Complete!
"""

from .cognitive_mesh import router as cognitive_mesh_router
from .universal import router as universal_router
from .zero_config import router as zero_config_router
from .suggestions import router as suggestions_router

__all__ = [
    "cognitive_mesh_router",
    "universal_router",
    "zero_config_router",
    "suggestions_router",
]