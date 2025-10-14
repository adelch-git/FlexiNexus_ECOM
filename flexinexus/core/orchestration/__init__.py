"""
Pipeline Orchestration - Complete Zero-Config API Integration.

This module orchestrates the complete pipeline:
    API URL → Discovery → Schema → Ontology → Adapter → Deploy

The breakthrough that enables true plug-and-play integration.
"""

# Make imports optional to avoid blocking on reliability module
try:
    from .pipeline_orchestrator import (
        PipelineOrchestrator,
        PipelineConfig,
        PipelineResult,
        PipelineStage,
        get_pipeline_orchestrator,
    )
    PIPELINE_AVAILABLE = True
except (ImportError, RuntimeError) as e:
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"Pipeline orchestrator not available (non-critical): {e}")
    PIPELINE_AVAILABLE = False
    PipelineOrchestrator = None
    PipelineConfig = None
    PipelineResult = None
    PipelineStage = None
    get_pipeline_orchestrator = None

__all__ = [
    "PipelineOrchestrator",
    "PipelineConfig",
    "PipelineResult",
    "PipelineStage",
    "get_pipeline_orchestrator",
    "PIPELINE_AVAILABLE",
]

