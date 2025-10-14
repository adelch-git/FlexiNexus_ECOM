"""
Metrics module for V2 suggestions (Standalone).

Prometheus metrics for monitoring:
- Request counters (total, success, error)
- Latency histograms (total, token, search, cache)
- Cache hit/miss rates
- Error tracking

Zero dependencies on app.config, app.metrics.
Optional Prometheus integration (graceful fallback).
"""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Optional, Dict, Any, Generator

logger = logging.getLogger("app.routers_v2.suggestions.metrics")

# ============================================================================
# Prometheus Client (Optional)
# ============================================================================

try:
    from prometheus_client import Counter, Histogram, Gauge

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    Counter = None
    Histogram = None
    Gauge = None


# ============================================================================
# Metrics Registry
# ============================================================================

class SuggestionsMetrics:
    """
    Metrics collector for V2 suggestions.

    Features:
    - Request counters (total, by status, by platform)
    - Latency histograms (total, token, search, cache)
    - Cache hit/miss counters
    - Error counters
    - Graceful fallback if Prometheus unavailable
    """

    def __init__(self, enabled: bool = True):
        """
        Initialize metrics collector.

        Args:
            enabled: Enable metrics collection (default: True)
        """
        self.enabled = enabled and PROMETHEUS_AVAILABLE

        if not self.enabled:
            if not PROMETHEUS_AVAILABLE:
                logger.warning("prometheus_client not installed. Metrics disabled.")
            else:
                logger.info("Metrics disabled by configuration.")
            return

        self._init_metrics()
        logger.info("Prometheus metrics initialized for V2 suggestions")

    def _init_metrics(self):
        """Initialize Prometheus metrics."""
        if not self.enabled:
            return

        # Request counters
        self.requests_total = Counter(
            "giftgenie_v2_requests_total",
            "Total V2 suggestion requests",
            labelnames=["platform", "status"],
        )

        self.cache_hits = Counter(
            "giftgenie_v2_cache_hits_total",
            "Total V2 cache hits",
            labelnames=["platform"],
        )

        self.cache_misses = Counter(
            "giftgenie_v2_cache_misses_total",
            "Total V2 cache misses",
            labelnames=["platform"],
        )

        self.errors_total = Counter(
            "giftgenie_v2_errors_total",
            "Total V2 errors",
            labelnames=["platform", "error_type"],
        )

        # Latency histograms
        self.latency_seconds = Histogram(
            "giftgenie_v2_latency_seconds",
            "V2 request latency (total)",
            labelnames=["platform"],
            buckets=(0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0),
        )

        self.token_latency_seconds = Histogram(
            "giftgenie_v2_token_latency_seconds",
            "V2 OAuth token fetch latency",
            labelnames=["platform"],
            buckets=(0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 3.0),
        )

        self.search_latency_seconds = Histogram(
            "giftgenie_v2_search_latency_seconds",
            "V2 search API latency",
            labelnames=["platform"],
            buckets=(0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 3.0, 5.0),
        )

        self.cache_latency_seconds = Histogram(
            "giftgenie_v2_cache_latency_seconds",
            "V2 cache lookup latency",
            labelnames=["platform", "hit"],
            buckets=(0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05),
        )

        # Gauges
        self.results_count = Gauge(
            "giftgenie_v2_results_count",
            "Number of results returned",
            labelnames=["platform"],
        )

    # ========================================================================
    # Recording Methods
    # ========================================================================

    def record_request(self, platform: str, status: str) -> None:
        """
        Record a request.

        Args:
            platform: Platform name (e.g., "ebay")
            status: Status ("ok", "empty", "error")
        """
        if not self.enabled:
            return

        try:
            self.requests_total.labels(platform=platform, status=status).inc()
        except Exception as exc:
            logger.debug(f"Failed to record request metric: {exc}")

    def record_latency(self, platform: str, latency_seconds: float) -> None:
        """
        Record total request latency.

        Args:
            platform: Platform name
            latency_seconds: Latency in seconds
        """
        if not self.enabled:
            return

        try:
            self.latency_seconds.labels(platform=platform).observe(latency_seconds)
        except Exception as exc:
            logger.debug(f"Failed to record latency metric: {exc}")

    def record_token_latency(self, platform: str, latency_seconds: float) -> None:
        """
        Record OAuth token fetch latency.

        Args:
            platform: Platform name
            latency_seconds: Latency in seconds
        """
        if not self.enabled:
            return

        try:
            self.token_latency_seconds.labels(platform=platform).observe(latency_seconds)
        except Exception as exc:
            logger.debug(f"Failed to record token latency metric: {exc}")

    def record_search_latency(self, platform: str, latency_seconds: float) -> None:
        """
        Record search API latency.

        Args:
            platform: Platform name
            latency_seconds: Latency in seconds
        """
        if not self.enabled:
            return

        try:
            self.search_latency_seconds.labels(platform=platform).observe(latency_seconds)
        except Exception as exc:
            logger.debug(f"Failed to record search latency metric: {exc}")

    def record_cache_hit(self, platform: str) -> None:
        """
        Record cache hit.

        Args:
            platform: Platform name
        """
        if not self.enabled:
            return

        try:
            self.cache_hits.labels(platform=platform).inc()
            self.cache_latency_seconds.labels(platform=platform, hit="true").observe(0.0001)
        except Exception as exc:
            logger.debug(f"Failed to record cache hit metric: {exc}")

    def record_cache_miss(self, platform: str) -> None:
        """
        Record cache miss.

        Args:
            platform: Platform name
        """
        if not self.enabled:
            return

        try:
            self.cache_misses.labels(platform=platform).inc()
        except Exception as exc:
            logger.debug(f"Failed to record cache miss metric: {exc}")

    def record_error(self, platform: str, error_type: str) -> None:
        """
        Record error.

        Args:
            platform: Platform name
            error_type: Error type (e.g., "validation", "api", "timeout")
        """
        if not self.enabled:
            return

        try:
            self.errors_total.labels(platform=platform, error_type=error_type).inc()
        except Exception as exc:
            logger.debug(f"Failed to record error metric: {exc}")

    def record_results_count(self, platform: str, count: int) -> None:
        """
        Record number of results returned.

        Args:
            platform: Platform name
            count: Number of results
        """
        if not self.enabled:
            return

        try:
            self.results_count.labels(platform=platform).set(count)
        except Exception as exc:
            logger.debug(f"Failed to record results count metric: {exc}")

    # ========================================================================
    # Context Managers (for timing)
    # ========================================================================

    @contextmanager
    def time_request(self, platform: str) -> Generator[None, None, None]:
        """
        Context manager to time a full request.

        Usage:
            with metrics.time_request("ebay"):
                # ... request logic ...
        """
        if not self.enabled:
            yield
            return

        start = time.perf_counter()
        try:
            yield
        finally:
            latency = time.perf_counter() - start
            self.record_latency(platform, latency)

    @contextmanager
    def time_token_fetch(self, platform: str) -> Generator[None, None, None]:
        """
        Context manager to time OAuth token fetch.

        Usage:
            with metrics.time_token_fetch("ebay"):
                # ... token fetch logic ...
        """
        if not self.enabled:
            yield
            return

        start = time.perf_counter()
        try:
            yield
        finally:
            latency = time.perf_counter() - start
            self.record_token_latency(platform, latency)

    @contextmanager
    def time_search(self, platform: str) -> Generator[None, None, None]:
        """
        Context manager to time search API call.

        Usage:
            with metrics.time_search("ebay"):
                # ... search logic ...
        """
        if not self.enabled:
            yield
            return

        start = time.perf_counter()
        try:
            yield
        finally:
            latency = time.perf_counter() - start
            self.record_search_latency(platform, latency)


# ============================================================================
# Global Metrics Instance (Lazy)
# ============================================================================

_metrics_instance: Optional[SuggestionsMetrics] = None


def get_metrics(enabled: bool = True) -> SuggestionsMetrics:
    """
    Get global metrics instance (singleton).

    Args:
        enabled: Enable metrics collection

    Returns:
        SuggestionsMetrics instance
    """
    global _metrics_instance

    if _metrics_instance is None:
        _metrics_instance = SuggestionsMetrics(enabled=enabled)

    return _metrics_instance


# ============================================================================
# Convenience Functions
# ============================================================================

def record_request(platform: str, status: str) -> None:
    """Record a request (convenience function)."""
    get_metrics().record_request(platform, status)


def record_latency(platform: str, latency_seconds: float) -> None:
    """Record total latency (convenience function)."""
    get_metrics().record_latency(platform, latency_seconds)


def record_cache_hit(platform: str) -> None:
    """Record cache hit (convenience function)."""
    get_metrics().record_cache_hit(platform)


def record_cache_miss(platform: str) -> None:
    """Record cache miss (convenience function)."""
    get_metrics().record_cache_miss(platform)


def record_error(platform: str, error_type: str) -> None:
    """Record error (convenience function)."""
    get_metrics().record_error(platform, error_type)


__all__ = [
    "SuggestionsMetrics",
    "get_metrics",
    "record_request",
    "record_latency",
    "record_cache_hit",
    "record_cache_miss",
    "record_error",
    "PROMETHEUS_AVAILABLE",
]
