"""
Comprehensive metrics collection for FlexiNexus.

Business metrics, performance metrics, and operational metrics
with proper labeling and dimensional analysis.
"""

from __future__ import annotations

import time
import functools
from typing import Any, Dict, Optional, Callable
from contextlib import contextmanager

try:
    from opentelemetry import metrics
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False

from .telemetry import get_meter

# Metrics instances (lazy-loaded)
_meter: Optional[Any] = None
_metrics_cache: Dict[str, Any] = {}


class NoOpMetric:
    """No-op metric for when OpenTelemetry is not available."""
    def add(self, *args, **kwargs): pass
    def record(self, *args, **kwargs): pass
    def set(self, *args, **kwargs): pass


def _get_or_create_metric(metric_name: str, metric_type: str, **kwargs) -> Any:
    """Get or create a metric instrument."""
    global _meter, _metrics_cache

    if _meter is None:
        _meter = get_meter("flexinexus.metrics")

    # Return no-op metric if OpenTelemetry not available
    if _meter is None or not METRICS_AVAILABLE:
        return NoOpMetric()

    cache_key = f"{metric_type}:{metric_name}"
    if cache_key not in _metrics_cache:
        if metric_type == "counter":
            _metrics_cache[cache_key] = _meter.create_counter(metric_name, **kwargs)
        elif metric_type == "histogram":
            _metrics_cache[cache_key] = _meter.create_histogram(metric_name, **kwargs)
        elif metric_type == "gauge":
            _metrics_cache[cache_key] = _meter.create_observable_gauge(metric_name, **kwargs)
        else:
            raise ValueError(f"Unknown metric type: {metric_type}")

    return _metrics_cache[cache_key]


class MetricsCollector:
    """Central metrics collector for FlexiNexus."""

    def __init__(self):
        # API Metrics
        self.api_requests_total = _get_or_create_metric(
            "flexinexus_api_requests_total",
            "counter",
            description="Total number of API requests",
            unit="1"
        )

        self.api_request_duration = _get_or_create_metric(
            "flexinexus_api_request_duration_seconds",
            "histogram",
            description="API request duration in seconds",
            unit="s"
        )

        # Ontology Metrics
        self.ontology_generations_total = _get_or_create_metric(
            "flexinexus_ontology_generations_total",
            "counter",
            description="Total number of ontology generations",
            unit="1"
        )

        self.ontology_generation_duration = _get_or_create_metric(
            "flexinexus_ontology_generation_duration_seconds",
            "histogram",
            description="Ontology generation duration in seconds",
            unit="s"
        )

        self.ontology_confidence_score = _get_or_create_metric(
            "flexinexus_ontology_confidence_score",
            "histogram",
            description="Ontology confidence scores",
            unit="1"
        )

        # Adapter Metrics
        self.adapter_requests_total = _get_or_create_metric(
            "flexinexus_adapter_requests_total",
            "counter",
            description="Total number of adapter requests",
            unit="1"
        )

        self.adapter_request_duration = _get_or_create_metric(
            "flexinexus_adapter_request_duration_seconds",
            "histogram",
            description="Adapter request duration in seconds",
            unit="s"
        )

        self.adapter_errors_total = _get_or_create_metric(
            "flexinexus_adapter_errors_total",
            "counter",
            description="Total number of adapter errors",
            unit="1"
        )

        # Cache Metrics
        self.cache_operations_total = _get_or_create_metric(
            "flexinexus_cache_operations_total",
            "counter",
            description="Total number of cache operations",
            unit="1"
        )

        self.cache_hit_ratio = _get_or_create_metric(
            "flexinexus_cache_hit_ratio",
            "histogram",
            description="Cache hit ratio",
            unit="1"
        )

        # Neural Network Metrics (for future ML features)
        self.ml_inference_duration = _get_or_create_metric(
            "flexinexus_ml_inference_duration_seconds",
            "histogram",
            description="ML model inference duration",
            unit="s"
        )

        self.ml_model_accuracy = _get_or_create_metric(
            "flexinexus_ml_model_accuracy",
            "histogram",
            description="ML model accuracy scores",
            unit="1"
        )

        # Business Metrics
        self.zero_config_integrations_total = _get_or_create_metric(
            "flexinexus_zero_config_integrations_total",
            "counter",
            description="Total number of zero-config integrations completed",
            unit="1"
        )

        self.api_discoveries_total = _get_or_create_metric(
            "flexinexus_api_discoveries_total",
            "counter",
            description="Total number of API discoveries",
            unit="1"
        )

        # System Metrics
        self.active_connections = _get_or_create_metric(
            "flexinexus_active_connections",
            "gauge",
            description="Number of active connections",
            unit="1"
        )


# Global metrics collector instance
metrics_collector = MetricsCollector()


def track_api_request(
    method: str,
    endpoint: str,
    status_code: int,
    duration: float,
    user_agent: Optional[str] = None
) -> None:
    """Track API request metrics."""
    labels = {
        "method": method,
        "endpoint": endpoint,
        "status_code": str(status_code),
        "status_class": f"{status_code // 100}xx"
    }

    if user_agent:
        labels["user_agent"] = user_agent[:50]  # Truncate for cardinality

    metrics_collector.api_requests_total.add(1, labels)
    metrics_collector.api_request_duration.record(duration, labels)


def track_ontology_generation(
    platform: str,
    generation_type: str,  # static, dynamic, hybrid
    confidence: float,
    duration: float,
    concept_count: int,
    success: bool = True
) -> None:
    """Track ontology generation metrics."""
    labels = {
        "platform": platform,
        "type": generation_type,
        "success": str(success).lower()
    }

    metrics_collector.ontology_generations_total.add(1, labels)
    metrics_collector.ontology_generation_duration.record(duration, labels)
    metrics_collector.ontology_confidence_score.record(confidence, labels)

    # Additional business metrics
    if success:
        metrics_collector.zero_config_integrations_total.add(1, {"platform": platform})


def track_adapter_performance(
    platform: str,
    operation: str,  # search, details, taxonomy
    duration: float,
    success: bool = True,
    error_type: Optional[str] = None,
    cache_hit: Optional[bool] = None
) -> None:
    """Track adapter performance metrics."""
    labels = {
        "platform": platform,
        "operation": operation,
        "success": str(success).lower()
    }

    if cache_hit is not None:
        labels["cache_hit"] = str(cache_hit).lower()

    metrics_collector.adapter_requests_total.add(1, labels)
    metrics_collector.adapter_request_duration.record(duration, labels)

    if not success and error_type:
        error_labels = {**labels, "error_type": error_type}
        metrics_collector.adapter_errors_total.add(1, error_labels)


def track_cache_operation(
    cache_type: str,  # redis, memory
    operation: str,   # get, set, delete
    hit: bool,
    duration: Optional[float] = None
) -> None:
    """Track cache operation metrics."""
    labels = {
        "cache_type": cache_type,
        "operation": operation,
        "result": "hit" if hit else "miss"
    }

    metrics_collector.cache_operations_total.add(1, labels)

    if duration is not None:
        metrics_collector.cache_hit_ratio.record(1.0 if hit else 0.0, labels)


def track_ml_inference(
    model_name: str,
    duration: float,
    accuracy: Optional[float] = None,
    success: bool = True
) -> None:
    """Track ML model inference metrics."""
    labels = {
        "model": model_name,
        "success": str(success).lower()
    }

    metrics_collector.ml_inference_duration.record(duration, labels)

    if accuracy is not None:
        metrics_collector.ml_model_accuracy.record(accuracy, labels)


def track_api_discovery(
    url: str,
    discovery_method: str,  # openapi, graphql, rest_analysis
    success: bool = True,
    endpoints_found: int = 0
) -> None:
    """Track API discovery metrics."""
    labels = {
        "method": discovery_method,
        "success": str(success).lower()
    }

    metrics_collector.api_discoveries_total.add(1, labels)


# Decorators for automatic metrics collection

def metrics_timer(
    metric_name: str,
    labels: Optional[Dict[str, str]] = None
):
    """Decorator to automatically time function execution."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                success = False
                raise
            finally:
                duration = time.time() - start_time
                final_labels = (labels or {}).copy()
                final_labels["success"] = str(success).lower()

                # Get or create histogram metric
                histogram = _get_or_create_metric(
                    f"flexinexus_{metric_name}_duration_seconds",
                    "histogram",
                    description=f"{metric_name} execution duration",
                    unit="s"
                )
                histogram.record(duration, final_labels)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                success = False
                raise
            finally:
                duration = time.time() - start_time
                final_labels = (labels or {}).copy()
                final_labels["success"] = str(success).lower()

                # Get or create histogram metric
                histogram = _get_or_create_metric(
                    f"flexinexus_{metric_name}_duration_seconds",
                    "histogram",
                    description=f"{metric_name} execution duration",
                    unit="s"
                )
                histogram.record(duration, final_labels)

        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


@contextmanager
def measure_time(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Context manager for measuring execution time."""
    start_time = time.time()
    try:
        yield
        success = True
    except Exception:
        success = False
        raise
    finally:
        duration = time.time() - start_time
        final_labels = (labels or {}).copy()
        final_labels["success"] = str(success).lower()

        # Get or create histogram metric
        histogram = _get_or_create_metric(
            f"flexinexus_{metric_name}_duration_seconds",
            "histogram",
            description=f"{metric_name} execution duration",
            unit="s"
        )
        histogram.record(duration, final_labels)


# Business intelligence metrics helpers

def track_zero_config_success(
    platform: str,
    time_to_integration: float,
    api_url: str,
    endpoints_discovered: int
) -> None:
    """Track successful zero-config integration."""
    labels = {
        "platform": platform,
        "domain": api_url.split("//")[1].split("/")[0] if "//" in api_url else "unknown"
    }

    # Track the main business metric
    metrics_collector.zero_config_integrations_total.add(1, labels)

    # Track time-to-value metric
    time_to_value_histogram = _get_or_create_metric(
        "flexinexus_time_to_integration_seconds",
        "histogram",
        description="Time from API URL to working integration",
        unit="s"
    )
    time_to_value_histogram.record(time_to_integration, labels)

    # Track API complexity
    complexity_histogram = _get_or_create_metric(
        "flexinexus_api_complexity_endpoints",
        "histogram",
        description="Number of endpoints discovered per API",
        unit="1"
    )
    complexity_histogram.record(endpoints_discovered, labels)


__all__ = [
    "MetricsCollector",
    "metrics_collector",
    "track_api_request",
    "track_ontology_generation",
    "track_adapter_performance",
    "track_cache_operation",
    "track_ml_inference",
    "track_api_discovery",
    "track_zero_config_success",
    "metrics_timer",
    "measure_time"
]