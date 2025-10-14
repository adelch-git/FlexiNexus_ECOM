"""
Distributed tracing utilities and decorators.

Advanced tracing patterns for FlexiNexus with automatic span creation,
custom attributes, and error tracking.
"""

from __future__ import annotations

import functools
import asyncio
from typing import Any, Dict, Optional, Callable, Union
from contextlib import contextmanager

try:
    from opentelemetry import trace
    from opentelemetry.trace import Status, StatusCode
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False

from .telemetry import get_tracer

# Global tracer instance
_tracer: Optional[Any] = None


class NoOpSpan:
    """No-op span for when OpenTelemetry is not available."""
    def set_status(self, status): pass
    def set_attribute(self, key, value): pass
    def record_exception(self, exc): pass
    def is_recording(self): return False
    def add_event(self, name, attributes=None): pass


@contextmanager
def noop_span():
    """No-op context manager when tracing is unavailable."""
    yield NoOpSpan()


def _get_tracer() -> trace.Tracer:
    """Get the application tracer."""
    global _tracer
    if _tracer is None:
        _tracer = get_tracer("flexinexus.tracing")
    return _tracer


class TracingInstrumentor:
    """Advanced tracing instrumentor for FlexiNexus operations."""

    def __init__(self, service_name: str = "flexinexus"):
        self.service_name = service_name
        self.tracer = _get_tracer()

    def trace_ontology_generation(
        self,
        platform: str,
        operation_type: str,
        api_url: Optional[str] = None
    ):
        """Decorator for tracing ontology generation operations."""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                with self.tracer.start_as_current_span(
                    f"ontology.generation.{operation_type}",
                    attributes={
                        "platform": platform,
                        "operation.type": operation_type,
                        "api.url": api_url or "unknown"
                    }
                ) as span:
                    try:
                        result = await func(*args, **kwargs)
                        span.set_status(Status(StatusCode.OK))

                        # Add result metrics as span attributes
                        if isinstance(result, dict):
                            if "concept_count" in result:
                                span.set_attribute("ontology.concepts.count", result["concept_count"])
                            if "confidence_score" in result:
                                span.set_attribute("ontology.confidence.score", result["confidence_score"])

                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        raise

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                with self.tracer.start_as_current_span(
                    f"ontology.generation.{operation_type}",
                    attributes={
                        "platform": platform,
                        "operation.type": operation_type,
                        "api.url": api_url or "unknown"
                    }
                ) as span:
                    try:
                        result = func(*args, **kwargs)
                        span.set_status(Status(StatusCode.OK))

                        # Add result metrics as span attributes
                        if isinstance(result, dict):
                            if "concept_count" in result:
                                span.set_attribute("ontology.concepts.count", result["concept_count"])
                            if "confidence_score" in result:
                                span.set_attribute("ontology.confidence.score", result["confidence_score"])

                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        raise

            return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        return decorator

    def trace_adapter_call(self, platform: str, operation: str):
        """Decorator for tracing adapter API calls."""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                with self.tracer.start_as_current_span(
                    f"adapter.{platform}.{operation}",
                    attributes={
                        "adapter.platform": platform,
                        "adapter.operation": operation
                    }
                ) as span:
                    try:
                        result = await func(*args, **kwargs)
                        span.set_status(Status(StatusCode.OK))

                        # Track result metadata
                        if isinstance(result, dict):
                            if "total_results" in result:
                                span.set_attribute("adapter.results.count", result["total_results"])
                            if "cache_hit" in result:
                                span.set_attribute("adapter.cache.hit", result["cache_hit"])

                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        raise

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                with self.tracer.start_as_current_span(
                    f"adapter.{platform}.{operation}",
                    attributes={
                        "adapter.platform": platform,
                        "adapter.operation": operation
                    }
                ) as span:
                    try:
                        result = func(*args, **kwargs)
                        span.set_status(Status(StatusCode.OK))

                        # Track result metadata
                        if isinstance(result, dict):
                            if "total_results" in result:
                                span.set_attribute("adapter.results.count", result["total_results"])
                            if "cache_hit" in result:
                                span.set_attribute("adapter.cache.hit", result["cache_hit"])

                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        raise

            return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        return decorator


# Global instrumentor instance
tracing_instrumentor = TracingInstrumentor()


def trace_function(
    operation_name: str,
    attributes: Optional[Dict[str, Union[str, int, float, bool]]] = None
):
    """Generic decorator for tracing any function."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = _get_tracer()
            with tracer.start_as_current_span(
                operation_name,
                attributes=attributes or {}
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = _get_tracer()
            with tracer.start_as_current_span(
                operation_name,
                attributes=attributes or {}
            ) as span:
                try:
                    result = func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator


def trace_async_function(
    operation_name: str,
    attributes: Optional[Dict[str, Union[str, int, float, bool]]] = None
):
    """Decorator specifically for async functions."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = _get_tracer()
            with tracer.start_as_current_span(
                operation_name,
                attributes=attributes or {}
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise
        return wrapper
    return decorator


@contextmanager
def create_span(
    operation_name: str,
    attributes: Optional[Dict[str, Union[str, int, float, bool]]] = None
):
    """Context manager for creating manual spans."""
    tracer = _get_tracer()

    # Use no-op span if OpenTelemetry is not available
    if tracer is None or not OTEL_AVAILABLE:
        with noop_span() as span:
            yield span
        return

    with tracer.start_as_current_span(
        operation_name,
        attributes=attributes or {}
    ) as span:
        try:
            yield span
            if OTEL_AVAILABLE:
                span.set_status(Status(StatusCode.OK))
        except Exception as e:
            if OTEL_AVAILABLE:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
            raise


def add_span_attributes(attributes: Dict[str, Union[str, int, float, bool]]) -> None:
    """Add attributes to the current active span."""
    if not OTEL_AVAILABLE:
        return
    current_span = trace.get_current_span()
    if current_span.is_recording():
        for key, value in attributes.items():
            current_span.set_attribute(key, value)


def add_span_event(
    name: str,
    attributes: Optional[Dict[str, Union[str, int, float, bool]]] = None
) -> None:
    """Add an event to the current active span."""
    if not OTEL_AVAILABLE:
        return
    current_span = trace.get_current_span()
    if current_span.is_recording():
        current_span.add_event(name, attributes or {})


class BusinessOperationTracer:
    """Specialized tracer for business-critical operations."""

    @staticmethod
    def trace_zero_config_integration(api_url: str, platform: str):
        """Trace zero-config API integration workflow."""
        return trace_function(
            "business.zero_config_integration",
            attributes={
                "api.url": api_url,
                "platform": platform,
                "business.operation": "zero_config_integration"
            }
        )

    @staticmethod
    def trace_api_discovery(discovery_method: str):
        """Trace API discovery operations."""
        return trace_function(
            "business.api_discovery",
            attributes={
                "discovery.method": discovery_method,
                "business.operation": "api_discovery"
            }
        )

    @staticmethod
    def trace_universal_engine_request():
        """Trace universal engine processing."""
        return trace_function(
            "business.universal_engine",
            attributes={
                "engine.type": "universal",
                "business.operation": "universal_processing"
            }
        )


# Business tracer instance
business_tracer = BusinessOperationTracer()


__all__ = [
    "TracingInstrumentor",
    "tracing_instrumentor",
    "trace_function",
    "trace_async_function",
    "create_span",
    "add_span_attributes",
    "add_span_event",
    "BusinessOperationTracer",
    "business_tracer"
]