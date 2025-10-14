"""
FlexiNexus Observability Module

Modern observability stack with OpenTelemetry, Prometheus, and Jaeger.
Production-ready with automatic instrumentation and comprehensive metrics.
"""

from .telemetry import setup_telemetry, get_tracer, get_meter
from .metrics import (
    MetricsCollector,
    track_api_request,
    track_ontology_generation,
    track_adapter_performance,
    track_cache_operation
)
from .tracing import (
    TracingInstrumentor,
    trace_function,
    trace_async_function,
    create_span
)

__all__ = [
    "setup_telemetry",
    "get_tracer",
    "get_meter",
    "MetricsCollector",
    "track_api_request",
    "track_ontology_generation",
    "track_adapter_performance",
    "track_cache_operation",
    "TracingInstrumentor",
    "trace_function",
    "trace_async_function",
    "create_span"
]