"""
Monitoring Package - Unified monitoring for Phase 3 components.

Provides:
- Prometheus metrics integration
- Health checks integration
- Performance tracking
- Statistics helpers

Phase 3 Sprint 4 - Monitoring integration.
"""

from .phase3_metrics import (
    track_discovery,
    track_generation,
    track_deployment,
    track_pipeline,
    track_pipeline_stage,
    get_metrics_registry,
)

from .phase3_health import (
    check_discovery_engine,
    check_generation_engine,
    check_deployment_system,
    check_pipeline_orchestrator,
    check_all_phase3,
    PHASE3_HEALTH_CHECKS,
)

__all__ = [
    # Metrics
    "track_discovery",
    "track_generation",
    "track_deployment",
    "track_pipeline",
    "track_pipeline_stage",
    "get_metrics_registry",
    # Health Checks
    "check_discovery_engine",
    "check_generation_engine",
    "check_deployment_system",
    "check_pipeline_orchestrator",
    "check_all_phase3",
    "PHASE3_HEALTH_CHECKS",
]

