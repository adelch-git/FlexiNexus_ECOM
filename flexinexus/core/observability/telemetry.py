"""
OpenTelemetry setup and configuration.

Modern observability with automatic instrumentation, distributed tracing,
and comprehensive metrics collection.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

# OpenTelemetry imports - all made optional for graceful degradation
try:
    from opentelemetry import trace, metrics
    from opentelemetry.propagate import set_global_textmap
    from opentelemetry.propagators.b3 import B3MultiFormat
    from opentelemetry.propagators.composite import CompositePropagator
    from opentelemetry.propagators.tracecontext import TraceContextPropagator
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("OpenTelemetry not available (install requirements-core.txt for observability)")

# Optional - FastAPI instrumentation
try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    FASTAPI_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    FASTAPI_INSTRUMENTATION_AVAILABLE = False

# Optional - HTTPX instrumentation
try:
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    HTTPX_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    HTTPX_INSTRUMENTATION_AVAILABLE = False

# Optional - Prometheus
try:
    from opentelemetry.exporter.prometheus import PrometheusMetricReader
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

# Optional imports (require requirements-observability.txt)
try:
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.propagators.jaeger import JaegerPropagator
    JAEGER_AVAILABLE = True
except ImportError:
    JAEGER_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.info("Jaeger exporter not available (install requirements-observability.txt)")

try:
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    REDIS_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    REDIS_INSTRUMENTATION_AVAILABLE = False

try:
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    SQLALCHEMY_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    SQLALCHEMY_INSTRUMENTATION_AVAILABLE = False

try:
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    REQUESTS_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    REQUESTS_INSTRUMENTATION_AVAILABLE = False

logger = logging.getLogger("app.observability.telemetry")

# Global instances
_tracer: Optional[trace.Tracer] = None
_meter: Optional[metrics.Meter] = None


def setup_telemetry(
    service_name: str = "flexinexus-backend",
    service_version: str = "0.2.0",
    environment: str = "production",
    jaeger_endpoint: Optional[str] = None,
    otlp_endpoint: Optional[str] = None,
    prometheus_enabled: bool = True
) -> None:
    """
    Setup comprehensive OpenTelemetry instrumentation.

    Args:
        service_name: Name of the service
        service_version: Version of the service
        environment: Environment (dev, staging, prod)
        jaeger_endpoint: Jaeger collector endpoint
        otlp_endpoint: OTLP collector endpoint
        prometheus_enabled: Enable Prometheus metrics
    """
    global _tracer, _meter

    # Check if OpenTelemetry is available
    if not OTEL_AVAILABLE:
        logger.warning(
            "OpenTelemetry not available - telemetry disabled. "
            "Install requirements-core.txt for full observability."
        )
        return

    # Create resource
    resource = Resource.create({
        "service.name": service_name,
        "service.version": service_version,
        "service.namespace": "flexinexus",
        "deployment.environment": environment,
        "telemetry.sdk.name": "opentelemetry",
        "telemetry.sdk.language": "python",
        "telemetry.sdk.version": "1.20.0"
    })

    # Setup tracing
    _setup_tracing(resource, jaeger_endpoint, otlp_endpoint)

    # Setup metrics
    _setup_metrics(resource, prometheus_enabled, otlp_endpoint)

    # Setup propagators for distributed tracing
    _setup_propagators()

    # Auto-instrument frameworks
    _setup_auto_instrumentation()

    logger.info(
        "OpenTelemetry telemetry initialized for %s (v%s) in %s environment",
        service_name, service_version, environment
    )


def _setup_tracing(
    resource: Resource,
    jaeger_endpoint: Optional[str] = None,
    otlp_endpoint: Optional[str] = None
) -> None:
    """Setup distributed tracing with multiple exporters."""
    global _tracer

    tracer_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(tracer_provider)

    # Jaeger exporter (optional)
    if jaeger_endpoint and JAEGER_AVAILABLE:
        jaeger_exporter = JaegerExporter(
            agent_host_name=jaeger_endpoint,
            agent_port=14268,
        )
        tracer_provider.add_span_processor(
            BatchSpanProcessor(jaeger_exporter)
        )
        logger.info("Jaeger tracing enabled: %s", jaeger_endpoint)
    elif jaeger_endpoint and not JAEGER_AVAILABLE:
        logger.warning("Jaeger endpoint configured but Jaeger exporter not available (install requirements-observability.txt)")

    # OTLP exporter (for modern observability platforms)
    if otlp_endpoint:
        otlp_exporter = OTLPSpanExporter(
            endpoint=otlp_endpoint,
            headers={"api-key": os.getenv("OTLP_API_KEY", "")}
        )
        tracer_provider.add_span_processor(
            BatchSpanProcessor(otlp_exporter)
        )
        logger.info("OTLP tracing enabled: %s", otlp_endpoint)

    # Console exporter for development
    if os.getenv("OTEL_TRACES_CONSOLE", "false").lower() == "true":
        from opentelemetry.exporter.console import ConsoleSpanExporter
        tracer_provider.add_span_processor(
            BatchSpanProcessor(ConsoleSpanExporter())
        )
        logger.info("Console tracing enabled for development")

    _tracer = trace.get_tracer(__name__)


def _setup_metrics(
    resource: Resource,
    prometheus_enabled: bool = True,
    otlp_endpoint: Optional[str] = None
) -> None:
    """Setup metrics collection with multiple exporters."""
    global _meter

    readers = []

    # Prometheus exporter (optional)
    if prometheus_enabled and PROMETHEUS_AVAILABLE:
        prometheus_reader = PrometheusMetricReader()
        readers.append(prometheus_reader)
        logger.info("Prometheus metrics enabled")
    elif prometheus_enabled and not PROMETHEUS_AVAILABLE:
        logger.warning("Prometheus metrics requested but exporter not available (install opentelemetry-exporter-prometheus)")

    # OTLP metrics exporter
    if otlp_endpoint:
        otlp_metric_exporter = OTLPMetricExporter(
            endpoint=otlp_endpoint,
            headers={"api-key": os.getenv("OTLP_API_KEY", "")}
        )
        otlp_reader = PeriodicExportingMetricReader(
            exporter=otlp_metric_exporter,
            export_interval_millis=30000  # 30 seconds
        )
        readers.append(otlp_reader)
        logger.info("OTLP metrics enabled: %s", otlp_endpoint)

    # Console exporter for development
    if os.getenv("OTEL_METRICS_CONSOLE", "false").lower() == "true":
        from opentelemetry.exporter.console import ConsoleMetricExporter
        console_reader = PeriodicExportingMetricReader(
            exporter=ConsoleMetricExporter(),
            export_interval_millis=60000  # 1 minute
        )
        readers.append(console_reader)
        logger.info("Console metrics enabled for development")

    meter_provider = MeterProvider(resource=resource, metric_readers=readers)
    metrics.set_meter_provider(meter_provider)

    _meter = metrics.get_meter(__name__)


def _setup_propagators() -> None:
    """Setup trace context propagation for distributed tracing."""
    # Support multiple propagation formats for compatibility
    propagators = [
        TraceContextPropagator(),  # W3C standard
        B3MultiFormat(),           # Zipkin B3
    ]

    # Add Jaeger propagator if available
    if JAEGER_AVAILABLE:
        propagators.append(JaegerPropagator())
        logger.info("Trace propagators configured: W3C, B3, Jaeger")
    else:
        logger.info("Trace propagators configured: W3C, B3")

    set_global_textmap(CompositePropagator(propagators))


def _setup_auto_instrumentation() -> None:
    """Setup automatic instrumentation for common libraries."""
    try:
        # FastAPI instrumentation
        if FASTAPI_INSTRUMENTATION_AVAILABLE:
            try:
                FastAPIInstrumentor.instrument()
                logger.info("FastAPI auto-instrumentation enabled")
            except Exception as e:
                logger.debug("FastAPI instrumentation failed: %s", e)

        # HTTP client instrumentation
        if HTTPX_INSTRUMENTATION_AVAILABLE:
            try:
                HTTPXClientInstrumentor().instrument()
                logger.info("HTTPX client auto-instrumentation enabled")
            except Exception as e:
                logger.debug("HTTPX instrumentation failed: %s", e)

        # Requests instrumentation (optional)
        if REQUESTS_INSTRUMENTATION_AVAILABLE:
            try:
                RequestsInstrumentor().instrument()
                logger.info("Requests client auto-instrumentation enabled")
            except Exception as e:
                logger.debug("Requests instrumentation failed: %s", e)

        # Redis instrumentation (optional)
        if REDIS_INSTRUMENTATION_AVAILABLE:
            try:
                RedisInstrumentor().instrument()
                logger.info("Redis auto-instrumentation enabled")
            except Exception as e:
                logger.debug("Redis instrumentation failed: %s", e)

        # SQLAlchemy instrumentation (optional)
        if SQLALCHEMY_INSTRUMENTATION_AVAILABLE:
            try:
                SQLAlchemyInstrumentor().instrument()
                logger.info("SQLAlchemy auto-instrumentation enabled")
            except Exception as e:
                logger.debug("SQLAlchemy instrumentation failed: %s", e)

    except Exception as e:
        logger.warning("Some auto-instrumentation failed: %s", e)


def get_tracer(name: Optional[str] = None):
    """Get the application tracer."""
    global _tracer
    if not OTEL_AVAILABLE:
        return None
    if _tracer is None:
        setup_telemetry()
    return trace.get_tracer(name or __name__)


def get_meter(name: Optional[str] = None):
    """Get the application meter."""
    global _meter
    if not OTEL_AVAILABLE:
        return None
    if _meter is None:
        setup_telemetry()
    return metrics.get_meter(name or __name__)


def configure_from_environment() -> dict:
    """Configure telemetry from environment variables."""
    config = {
        "service_name": os.getenv("OTEL_SERVICE_NAME", "flexinexus-backend"),
        "service_version": os.getenv("OTEL_SERVICE_VERSION", "0.2.0"),
        "environment": os.getenv("ENVIRONMENT", "production"),
        "jaeger_endpoint": os.getenv("JAEGER_ENDPOINT"),
        "otlp_endpoint": os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"),
        "prometheus_enabled": os.getenv("PROMETHEUS_ENABLED", "true").lower() == "true"
    }

    # Auto-setup if environment variables are present
    if any(config.values()):
        setup_telemetry(**{k: v for k, v in config.items() if v is not None})

    return config


# Initialize telemetry if environment variables are set
if __name__ != "__main__":
    configure_from_environment()