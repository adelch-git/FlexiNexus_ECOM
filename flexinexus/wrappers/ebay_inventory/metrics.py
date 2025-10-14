"""
eBay Inventory Mapping - Metrics and Monitoring.

Production-ready Prometheus metrics for:
- API endpoint performance
- Recommendation engine metrics
- Database operations
- Cache hit rates
- Rate limiting

Architecture: Prometheus metrics with OpenTelemetry integration
Quality: Production-ready, comprehensive observability
"""

from __future__ import annotations

import logging
import time
from typing import Optional, Dict, Any
from contextlib import contextmanager

logger = logging.getLogger("app.wrappers.ebay_inventory.metrics")

# Try to import Prometheus client (optional dependency)
try:
    from prometheus_client import Counter, Histogram, Gauge, Info
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("Prometheus client not available - metrics disabled")


# ============================================================================
# METRICS REGISTRY
# ============================================================================

class EbayInventoryMetrics:
    """
    Prometheus metrics for eBay Inventory Mapping.
    
    Metrics:
    - HTTP requests (total, duration, errors)
    - Recommendations (generated, confidence, quality)
    - Database operations (queries, duration, errors)
    - Cache operations (hits, misses, hit rate)
    - Rate limiting (requests, denials)
    """
    
    def __init__(self, enabled: bool = True):
        """
        Initialize metrics.
        
        Args:
            enabled: Enable metrics collection
        """
        self.enabled = enabled and PROMETHEUS_AVAILABLE
        
        if not self.enabled:
            logger.info("Metrics disabled")
            return
        
        # ====================================================================
        # HTTP METRICS
        # ====================================================================
        
        self.http_requests_total = Counter(
            'ebay_inventory_http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status_code']
        )
        
        self.http_request_duration = Histogram(
            'ebay_inventory_http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
        )
        
        self.http_errors_total = Counter(
            'ebay_inventory_http_errors_total',
            'Total HTTP errors',
            ['method', 'endpoint', 'error_type']
        )
        
        # ====================================================================
        # RECOMMENDATION METRICS
        # ====================================================================
        
        self.recommendations_generated_total = Counter(
            'ebay_inventory_recommendations_generated_total',
            'Total recommendations generated',
            ['target_marketplace']
        )
        
        self.recommendation_confidence = Histogram(
            'ebay_inventory_recommendation_confidence',
            'Recommendation confidence scores',
            ['target_marketplace'],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        )
        
        self.recommendation_duration = Histogram(
            'ebay_inventory_recommendation_duration_seconds',
            'Recommendation generation duration',
            ['target_marketplace'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
        )
        
        self.recommendations_filtered_total = Counter(
            'ebay_inventory_recommendations_filtered_total',
            'Recommendations filtered by confidence threshold',
            ['target_marketplace']
        )
        
        # ====================================================================
        # DATABASE METRICS
        # ====================================================================
        
        self.db_queries_total = Counter(
            'ebay_inventory_db_queries_total',
            'Total database queries',
            ['operation', 'status']
        )
        
        self.db_query_duration = Histogram(
            'ebay_inventory_db_query_duration_seconds',
            'Database query duration',
            ['operation'],
            buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
        )
        
        self.db_connections_active = Gauge(
            'ebay_inventory_db_connections_active',
            'Active database connections'
        )
        
        # ====================================================================
        # CACHE METRICS
        # ====================================================================
        
        self.cache_hits_total = Counter(
            'ebay_inventory_cache_hits_total',
            'Total cache hits',
            ['cache_type', 'level']  # level: l1 or l2
        )
        
        self.cache_misses_total = Counter(
            'ebay_inventory_cache_misses_total',
            'Total cache misses',
            ['cache_type']
        )
        
        self.cache_hit_rate = Gauge(
            'ebay_inventory_cache_hit_rate',
            'Cache hit rate (0-1)',
            ['cache_type']
        )
        
        # ====================================================================
        # RATE LIMITING METRICS
        # ====================================================================
        
        self.rate_limit_requests_total = Counter(
            'ebay_inventory_rate_limit_requests_total',
            'Total rate limit checks',
            ['endpoint', 'result']  # result: allowed or denied
        )
        
        self.rate_limit_denials_total = Counter(
            'ebay_inventory_rate_limit_denials_total',
            'Total rate limit denials',
            ['endpoint']
        )
        
        # ====================================================================
        # BUSINESS METRICS
        # ====================================================================
        
        self.mappings_published_total = Counter(
            'ebay_inventory_mappings_published_total',
            'Total mappings published',
            ['target_marketplace', 'status']
        )
        
        self.mappings_previewed_total = Counter(
            'ebay_inventory_mappings_previewed_total',
            'Total mappings previewed',
            ['target_marketplace']
        )
        
        logger.info("✅ eBay Inventory metrics initialized")
    
    # ========================================================================
    # TRACKING METHODS
    # ========================================================================
    
    def track_http_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration: float
    ):
        """Track HTTP request."""
        if not self.enabled:
            return
        
        self.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status_code=status_code
        ).inc()
        
        self.http_request_duration.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)
    
    def track_http_error(self, method: str, endpoint: str, error_type: str):
        """Track HTTP error."""
        if not self.enabled:
            return
        
        self.http_errors_total.labels(
            method=method,
            endpoint=endpoint,
            error_type=error_type
        ).inc()
    
    def track_recommendation(
        self,
        target_marketplace: str,
        confidence: float,
        duration: float,
        count: int = 1
    ):
        """Track recommendation generation."""
        if not self.enabled:
            return
        
        self.recommendations_generated_total.labels(
            target_marketplace=target_marketplace
        ).inc(count)
        
        self.recommendation_confidence.labels(
            target_marketplace=target_marketplace
        ).observe(confidence)
        
        self.recommendation_duration.labels(
            target_marketplace=target_marketplace
        ).observe(duration)
    
    def track_db_query(self, operation: str, duration: float, success: bool):
        """Track database query."""
        if not self.enabled:
            return
        
        status = "success" if success else "error"
        
        self.db_queries_total.labels(
            operation=operation,
            status=status
        ).inc()
        
        self.db_query_duration.labels(
            operation=operation
        ).observe(duration)
    
    def track_cache_operation(
        self,
        cache_type: str,
        hit: bool,
        level: Optional[str] = None
    ):
        """Track cache operation."""
        if not self.enabled:
            return
        
        if hit:
            self.cache_hits_total.labels(
                cache_type=cache_type,
                level=level or "l1"
            ).inc()
        else:
            self.cache_misses_total.labels(
                cache_type=cache_type
            ).inc()
    
    def update_cache_hit_rate(self, cache_type: str, hit_rate: float):
        """Update cache hit rate gauge."""
        if not self.enabled:
            return
        
        self.cache_hit_rate.labels(
            cache_type=cache_type
        ).set(hit_rate)
    
    def track_rate_limit(self, endpoint: str, allowed: bool):
        """Track rate limit check."""
        if not self.enabled:
            return
        
        result = "allowed" if allowed else "denied"
        
        self.rate_limit_requests_total.labels(
            endpoint=endpoint,
            result=result
        ).inc()
        
        if not allowed:
            self.rate_limit_denials_total.labels(
                endpoint=endpoint
            ).inc()
    
    @contextmanager
    def track_duration(self, metric_name: str, **labels):
        """Context manager to track operation duration."""
        if not self.enabled:
            yield
            return
        
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            
            # Find the appropriate histogram metric
            if metric_name == "http_request":
                self.http_request_duration.labels(**labels).observe(duration)
            elif metric_name == "recommendation":
                self.recommendation_duration.labels(**labels).observe(duration)
            elif metric_name == "db_query":
                self.db_query_duration.labels(**labels).observe(duration)


# ============================================================================
# FACTORY FUNCTION
# ============================================================================

_metrics_instance: Optional[EbayInventoryMetrics] = None


def get_ebay_inventory_metrics() -> EbayInventoryMetrics:
    """
    Get or create eBay inventory metrics (singleton).
    
    Returns:
        EbayInventoryMetrics instance
    """
    global _metrics_instance
    
    if _metrics_instance is None:
        _metrics_instance = EbayInventoryMetrics(enabled=PROMETHEUS_AVAILABLE)
        logger.info("Created EbayInventoryMetrics instance")
    
    return _metrics_instance


__all__ = [
    "EbayInventoryMetrics",
    "get_ebay_inventory_metrics",
]

