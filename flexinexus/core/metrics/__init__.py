"""Production metrics and monitoring for Gift Genie."""

from .prometheus import (
    MetricsRegistry,
    get_metrics_registry,
    init_metrics,
    track_adapter_request,
    track_search_request,
    track_llm_request
)

from .health import (
    HealthMonitor,
    HealthStatus,
    get_health_monitor,
    register_standard_checks,
    create_health_endpoint,
    create_readiness_endpoint,
    create_liveness_endpoint
)

__all__ = [
    # Prometheus metrics
    "MetricsRegistry",
    "get_metrics_registry",
    "init_metrics",
    "track_adapter_request",
    "track_search_request",
    "track_llm_request",

    # Health monitoring
    "HealthMonitor",
    "HealthStatus",
    "get_health_monitor",
    "register_standard_checks",
    "create_health_endpoint",
    "create_readiness_endpoint",
    "create_liveness_endpoint"
]