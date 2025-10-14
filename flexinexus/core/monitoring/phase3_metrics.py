"""
Phase 3 Metrics Helpers - Simplified Prometheus metrics tracking.

Production-ready helpers for tracking metrics in Phase 3 components:
- API Discovery
- Adapter Generation
- Deployment
- Pipeline Orchestration

No mocks - production-grade tracking.
"""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Import metrics registry
_metrics_registry: Optional[Any] = None

try:
    from flexinexus.core.metrics.prometheus import MetricsRegistry
    _metrics_registry = MetricsRegistry()
    METRICS_AVAILABLE = True
except Exception as e:
    logger.warning(f"Metrics not available: {e}")
    METRICS_AVAILABLE = False


def get_metrics_registry() -> Optional[Any]:
    """Get the global metrics registry."""
    return _metrics_registry


@contextmanager
def track_discovery(status: str = "success"):
    """
    Track API discovery metrics.
    
    Usage:
        with track_discovery(status="success") as tracker:
            result = await discover_api(url)
            tracker.set_endpoints(len(result.endpoints))
            tracker.set_confidence(result.confidence_score)
    
    Args:
        status: Discovery status (success, failed, timeout)
    """
    start_time = time.perf_counter()
    
    class DiscoveryTracker:
        def __init__(self):
            self.endpoints_count = 0
            self.confidence = 0.0
        
        def set_endpoints(self, count: int):
            self.endpoints_count = count
        
        def set_confidence(self, score: float):
            self.confidence = score
    
    tracker = DiscoveryTracker()
    
    try:
        yield tracker
        
        # Record metrics on success
        if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
            duration = time.perf_counter() - start_time
            
            # Counter
            _metrics_registry.discovery_requests_total.labels(status=status).inc()
            
            # Histograms
            _metrics_registry.discovery_duration.observe(duration)
            
            if tracker.endpoints_count > 0:
                _metrics_registry.discovery_endpoints_found.observe(tracker.endpoints_count)
            
            if tracker.confidence > 0:
                _metrics_registry.discovery_confidence_score.observe(tracker.confidence)
    
    except Exception as e:
        logger.error(f"Error tracking discovery metrics: {e}")
        # Don't fail the operation if metrics fail
        raise


@contextmanager
def track_generation(method: str = "template", status: str = "success"):
    """
    Track adapter generation metrics.
    
    Usage:
        with track_generation(method="llm", status="success") as tracker:
            adapter = await generate_adapter(...)
            tracker.set_validation_score(adapter.quality_score)
            if llm_fallback:
                tracker.set_llm_fallback()
    
    Args:
        method: Generation method (llm, template, hybrid)
        status: Generation status (success, failed, validation_error)
    """
    start_time = time.perf_counter()
    
    class GenerationTracker:
        def __init__(self):
            self.validation_score = 0.0
            self.llm_fallback = False
        
        def set_validation_score(self, score: float):
            self.validation_score = score
        
        def set_llm_fallback(self):
            self.llm_fallback = True
    
    tracker = GenerationTracker()
    
    try:
        yield tracker
        
        # Record metrics on success
        if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
            duration = time.perf_counter() - start_time
            
            # Counter
            _metrics_registry.generation_requests_total.labels(
                method=method,
                status=status
            ).inc()
            
            # Histograms
            _metrics_registry.generation_duration.labels(method=method).observe(duration)
            
            if tracker.validation_score > 0:
                _metrics_registry.generation_validation_score.observe(tracker.validation_score)
            
            if tracker.llm_fallback:
                _metrics_registry.generation_llm_fallback_total.inc()
    
    except Exception as e:
        logger.error(f"Error tracking generation metrics: {e}")
        raise


@contextmanager
def track_deployment(status: str = "deployed"):
    """
    Track deployment metrics.
    
    Usage:
        with track_deployment(status="deployed") as tracker:
            result = await deploy_adapter(...)
            if rollback:
                tracker.set_rollback("health_check_failed")
    
    Args:
        status: Deployment status (deployed, failed, rolled_back)
    """
    start_time = time.perf_counter()
    
    class DeploymentTracker:
        def __init__(self):
            self.rollback_reason = None
        
        def set_rollback(self, reason: str):
            self.rollback_reason = reason
    
    tracker = DeploymentTracker()
    
    try:
        yield tracker
        
        # Record metrics on success
        if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
            duration = time.perf_counter() - start_time
            
            # Counter
            _metrics_registry.deployment_requests_total.labels(status=status).inc()
            
            # Histogram
            _metrics_registry.deployment_duration.observe(duration)
            
            # Rollback counter
            if tracker.rollback_reason:
                _metrics_registry.deployment_rollbacks_total.labels(
                    reason=tracker.rollback_reason
                ).inc()
    
    except Exception as e:
        logger.error(f"Error tracking deployment metrics: {e}")
        raise


@contextmanager
def track_pipeline(status: str = "completed"):
    """
    Track end-to-end pipeline execution.
    
    Usage:
        with track_pipeline(status="completed") as tracker:
            result = await execute_pipeline(...)
            tracker.set_success_rate(0.95)
    
    Args:
        status: Pipeline status (completed, failed, timeout)
    """
    start_time = time.perf_counter()
    
    class PipelineTracker:
        def __init__(self):
            self.success_rate = 0.0
        
        def set_success_rate(self, rate: float):
            self.success_rate = rate
    
    tracker = PipelineTracker()
    
    try:
        yield tracker
        
        # Record metrics on success
        if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
            duration = time.perf_counter() - start_time
            
            # Counter
            _metrics_registry.pipeline_executions_total.labels(status=status).inc()
            
            # Histogram
            _metrics_registry.pipeline_duration.observe(duration)
            
            # Gauge
            if tracker.success_rate > 0:
                _metrics_registry.pipeline_success_rate.set(tracker.success_rate)
    
    except Exception as e:
        logger.error(f"Error tracking pipeline metrics: {e}")
        raise


@contextmanager
def track_pipeline_stage(stage: str):
    """
    Track individual pipeline stage duration.
    
    Usage:
        with track_pipeline_stage("discovery"):
            result = await discovery_stage(...)
    
    Args:
        stage: Stage name (discovery, analysis, generation, validation, testing, deployment)
    """
    start_time = time.perf_counter()
    
    try:
        yield
        
        # Record metrics on success
        if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
            duration = time.perf_counter() - start_time
            
            # Histogram
            _metrics_registry.pipeline_stage_duration.labels(stage=stage).observe(duration)
    
    except Exception as e:
        logger.error(f"Error tracking pipeline stage metrics: {e}")
        raise


def update_deployment_active_adapters(count: int):
    """
    Update the count of active deployed adapters.
    
    Args:
        count: Number of active adapters
    """
    if METRICS_AVAILABLE and _metrics_registry and _metrics_registry.enabled:
        _metrics_registry.deployment_active_adapters.set(count)


__all__ = [
    "track_discovery",
    "track_generation",
    "track_deployment",
    "track_pipeline",
    "track_pipeline_stage",
    "update_deployment_active_adapters",
    "get_metrics_registry",
]

