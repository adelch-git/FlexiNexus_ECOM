"""
Production Prometheus metrics for Gift Genie platform.
Comprehensive monitoring for all components.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, Any, Optional
from functools import wraps
from contextlib import contextmanager

# Prometheus client - optional dependency
try:
    from prometheus_client import (
        Counter, Histogram, Gauge, Info, Summary,
        CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
    )
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

logger = logging.getLogger("app.metrics.prometheus")


class MetricsRegistry:
    """Central registry for all Gift Genie metrics."""

    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        self.enabled = PROMETHEUS_AVAILABLE

        if not self.enabled:
            logger.warning("Prometheus client not available, metrics disabled")
            return

        self._init_metrics()

    def _init_metrics(self):
        """Initialize all metrics."""
        if not self.enabled:
            return

        # Application info
        self.app_info = Info(
            'gift_genie_app',
            'Gift Genie application information',
            registry=self.registry
        )

        # HTTP requests
        self.http_requests_total = Counter(
            'gift_genie_http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status_code'],
            registry=self.registry
        )

        self.http_request_duration = Histogram(
            'gift_genie_http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            registry=self.registry
        )

        # Adapter metrics
        self.adapter_requests_total = Counter(
            'gift_genie_adapter_requests_total',
            'Total adapter requests',
            ['platform', 'operation', 'status'],
            registry=self.registry
        )

        self.adapter_request_duration = Histogram(
            'gift_genie_adapter_request_duration_seconds',
            'Adapter request duration in seconds',
            ['platform', 'operation'],
            registry=self.registry
        )

        self.adapter_rate_limit_hits = Counter(
            'gift_genie_adapter_rate_limit_hits_total',
            'Total rate limit hits by adapter',
            ['platform'],
            registry=self.registry
        )

        self.adapter_circuit_breaker_state = Gauge(
            'gift_genie_adapter_circuit_breaker_state',
            'Circuit breaker state (0=closed, 1=open, 2=half-open)',
            ['platform'],
            registry=self.registry
        )

        # GraphQL adapter specifics
        self.adapter_graphql_cost_percent = Gauge(
            'gift_genie_adapter_graphql_cost_percent',
            'Adapter GraphQL cost usage percent',
            ['platform'],
            registry=self.registry
        )
        
        # Phase 3: API Discovery metrics
        self.discovery_requests_total = Counter(
            'gift_genie_discovery_requests_total',
            'Total API discovery requests',
            ['status'],
            registry=self.registry
        )
        
        self.discovery_duration = Histogram(
            'gift_genie_discovery_duration_seconds',
            'API discovery duration in seconds',
            registry=self.registry,
            buckets=(1, 5, 10, 15, 30, 60, 120)
        )
        
        self.discovery_endpoints_found = Histogram(
            'gift_genie_discovery_endpoints_found',
            'Number of endpoints discovered',
            registry=self.registry,
            buckets=(0, 1, 5, 10, 20, 50, 100, 200)
        )
        
        self.discovery_confidence_score = Histogram(
            'gift_genie_discovery_confidence_score',
            'Discovery confidence score (0-1)',
            registry=self.registry,
            buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )
        
        # Phase 3: Adapter Generation metrics
        self.generation_requests_total = Counter(
            'gift_genie_generation_requests_total',
            'Total adapter generation requests',
            ['method', 'status'],  # method: llm, template, hybrid
            registry=self.registry
        )
        
        self.generation_duration = Histogram(
            'gift_genie_generation_duration_seconds',
            'Adapter generation duration in seconds',
            ['method'],
            registry=self.registry,
            buckets=(1, 5, 10, 30, 60, 120, 300)
        )
        
        self.generation_validation_score = Histogram(
            'gift_genie_generation_validation_score',
            'Generated adapter validation score (0-100)',
            registry=self.registry,
            buckets=(0, 20, 40, 60, 70, 80, 90, 95, 100)
        )
        
        self.generation_llm_fallback_total = Counter(
            'gift_genie_generation_llm_fallback_total',
            'Total LLM to template fallbacks',
            registry=self.registry
        )
        
        # Phase 3: Deployment metrics
        self.deployment_requests_total = Counter(
            'gift_genie_deployment_requests_total',
            'Total deployment requests',
            ['status'],  # deployed, failed, rolled_back
            registry=self.registry
        )
        
        self.deployment_duration = Histogram(
            'gift_genie_deployment_duration_seconds',
            'Deployment duration in seconds',
            registry=self.registry,
            buckets=(0.1, 0.5, 1, 2, 3, 5, 10)
        )
        
        self.deployment_rollbacks_total = Counter(
            'gift_genie_deployment_rollbacks_total',
            'Total deployment rollbacks',
            ['reason'],
            registry=self.registry
        )
        
        self.deployment_active_adapters = Gauge(
            'gift_genie_deployment_active_adapters',
            'Number of active deployed adapters',
            registry=self.registry
        )
        
        # Phase 3: Pipeline metrics
        self.pipeline_executions_total = Counter(
            'gift_genie_pipeline_executions_total',
            'Total pipeline executions',
            ['status'],  # completed, failed, timeout
            registry=self.registry
        )
        
        self.pipeline_duration = Histogram(
            'gift_genie_pipeline_duration_seconds',
            'End-to-end pipeline duration in seconds',
            registry=self.registry,
            buckets=(30, 60, 120, 300, 600, 900, 1800)
        )
        
        self.pipeline_stage_duration = Histogram(
            'gift_genie_pipeline_stage_duration_seconds',
            'Pipeline stage duration in seconds',
            ['stage'],  # discovery, analysis, generation, validation, testing, deployment
            registry=self.registry,
            buckets=(1, 5, 10, 30, 60, 120, 300)
        )
        
        self.pipeline_success_rate = Gauge(
            'gift_genie_pipeline_success_rate',
            'Pipeline success rate (0-1)',
            registry=self.registry
        )
        self.adapter_backoff_hits_total = Counter(
            'gift_genie_adapter_backoff_hits_total',
            'Total backoff hits recorded by adapter',
            ['platform'],
            registry=self.registry
        )

        # Adapter failures by code and function/endpoint
        self.adapter_failures_total = Counter(
            'gift_genie_adapter_failures_total',
            'Adapter failures by status/code and function',
            ['platform', 'code', 'fn'],
            registry=self.registry
        )

        # Service up gauges (redis, ebay, shopify, amazon, llm)
        self.service_up = Gauge(
            'gift_genie_service_up',
            'Service availability (1 up, 0 down)',
            ['service'],
            registry=self.registry
        )

        # SLA thresholds (ms) — hot/cold
        self.sla_threshold_ms = Gauge(
            'gift_genie_sla_threshold_ms',
            'SLA p95 thresholds in milliseconds',
            ['type'],
            registry=self.registry
        )

        # Search metrics
        self.search_requests_total = Counter(
            'gift_genie_search_requests_total',
            'Total search requests',
            ['platform', 'query_type'],
            registry=self.registry
        )

        self.search_results_count = Histogram(
            'gift_genie_search_results_count',
            'Number of search results returned',
            ['platform'],
            buckets=[0, 1, 5, 10, 20, 50, 100, 200, 500, 1000],
            registry=self.registry
        )

        self.search_duration = Histogram(
            'gift_genie_search_duration_seconds',
            'Search request duration in seconds',
            ['platform'],
            registry=self.registry
        )

        # Ontology metrics
        self.ontology_generation_duration = Histogram(
            'gift_genie_ontology_generation_duration_seconds',
            'Ontology generation duration in seconds',
            ['platform'],
            registry=self.registry
        )

        self.ontology_concepts_generated = Histogram(
            'gift_genie_ontology_concepts_generated',
            'Number of concepts generated',
            ['platform'],
            buckets=[0, 10, 25, 50, 100, 200, 500, 1000],
            registry=self.registry
        )

        self.ontology_quality_score = Histogram(
            'gift_genie_ontology_quality_score',
            'Ontology quality score (0-1)',
            ['platform'],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
            registry=self.registry
        )

        # Cache metrics
        self.cache_operations_total = Counter(
            'gift_genie_cache_operations_total',
            'Total cache operations',
            ['operation', 'cache_type', 'status'],
            registry=self.registry
        )

        self.cache_hit_rate = Gauge(
            'gift_genie_cache_hit_rate',
            'Cache hit rate by cache type',
            ['cache_type'],
            registry=self.registry
        )

        self.cache_size = Gauge(
            'gift_genie_cache_size_bytes',
            'Cache size in bytes',
            ['cache_type'],
            registry=self.registry
        )

        # LLM metrics
        self.llm_requests_total = Counter(
            'gift_genie_llm_requests_total',
            'Total LLM requests',
            ['provider', 'model', 'operation', 'status'],
            registry=self.registry
        )

        self.llm_request_duration = Histogram(
            'gift_genie_llm_request_duration_seconds',
            'LLM request duration in seconds',
            ['provider', 'operation'],
            registry=self.registry
        )

        self.llm_tokens_used = Counter(
            'gift_genie_llm_tokens_used_total',
            'Total LLM tokens used',
            ['provider', 'model', 'token_type'],
            registry=self.registry
        )

        self.llm_cache_hit_rate = Gauge(
            'gift_genie_llm_cache_hit_rate',
            'LLM cache hit rate',
            ['provider'],
            registry=self.registry
        )

        # Database metrics
        self.db_connections_active = Gauge(
            'gift_genie_db_connections_active',
            'Active database connections',
            registry=self.registry
        )

        self.db_query_duration = Histogram(
            'gift_genie_db_query_duration_seconds',
            'Database query duration in seconds',
            ['operation'],
            registry=self.registry
        )

        self.db_queries_total = Counter(
            'gift_genie_db_queries_total',
            'Total database queries',
            ['operation', 'status'],
            registry=self.registry
        )

        # Business metrics
        self.recommendations_generated = Counter(
            'gift_genie_recommendations_generated_total',
            'Total recommendations generated',
            ['platform', 'quality_tier'],
            registry=self.registry
        )

        self.user_interactions = Counter(
            'gift_genie_user_interactions_total',
            'Total user interactions',
            ['interaction_type', 'session_type'],
            registry=self.registry
        )

        self.personalization_score = Histogram(
            'gift_genie_personalization_score',
            'Personalization effectiveness score',
            ['user_segment'],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
            registry=self.registry
        )

        # System health metrics
        self.system_cpu_usage = Gauge(
            'gift_genie_system_cpu_usage_percent',
            'System CPU usage percentage',
            registry=self.registry
        )

        self.system_memory_usage = Gauge(
            'gift_genie_system_memory_usage_bytes',
            'System memory usage in bytes',
            registry=self.registry
        )

        self.system_disk_usage = Gauge(
            'gift_genie_system_disk_usage_bytes',
            'System disk usage in bytes',
            ['mount_point'],
            registry=self.registry
        )

        logger.info("Prometheus metrics initialized")

        # Builder/Validation/Pruner/Synonyms custom counters
        self.builder_concepts_total = Counter(
            'giftgenie_builder_concepts_total',
            'Concepts generated by builder',
            ['platform'],
            registry=self.registry
        )
        self.builder_categories_seen_total = Counter(
            'giftgenie_builder_categories_seen_total',
            'Categories traversed by builder',
            ['platform'],
            registry=self.registry
        )
        self.builder_facets_seen_total = Counter(
            'giftgenie_builder_facets_seen_total',
            'Facet candidates seen by builder',
            ['platform'],
            registry=self.registry
        )
        self.validation_llm_calls_total = Counter(
            'giftgenie_validation_llm_calls_total',
            'Total LLM validations executed',
            registry=self.registry
        )
        self.validation_coverage_ratio = Gauge(
            'giftgenie_validation_coverage_ratio',
            'Empirical coverage ratio for validation',
            ['platform'],
            registry=self.registry
        )
        self.pruner_candidates_total = Counter(
            'giftgenie_pruner_candidates_total',
            'Pruner candidates total',
            ['platform'],
            registry=self.registry
        )
        self.pruner_inactivated_total = Counter(
            'giftgenie_pruner_inactivated_total',
            'Pruner inactivated concepts total',
            ['platform'],
            registry=self.registry
        )
        self.synonyms_suggested_total = Counter(
            'giftgenie_synonyms_suggested_total',
            'Synonyms suggested total',
            ['platform'],
            registry=self.registry
        )
        self.synonyms_merged_total = Counter(
            'giftgenie_synonyms_merged_total',
            'Synonyms merged total',
            ['platform'],
            registry=self.registry
        )
        self.slo_status = Gauge(
            'giftgenie_slo_status',
            'SLO status (1 ok, 0 breached)',
            ['platform', 'slo'],
            registry=self.registry
        )
        self.canary_rollbacks_total = Counter(
            'giftgenie_canary_rollbacks_total',
            'Total automatic canary rollbacks triggered',
            ['platform'],
            registry=self.registry
        )

        # Knowledge Base metrics (PHASE 4.5)
        self.kb_entries_total = Gauge(
            'gift_genie_kb_entries_total',
            'Total number of entries in the Knowledge Base',
            registry=self.registry
        )

        self.kb_queries_total = Counter(
            'gift_genie_kb_queries_total',
            'Total KB queries',
            ['result'],  # hit, miss, error
            registry=self.registry
        )

        self.kb_query_duration = Histogram(
            'gift_genie_kb_query_duration_seconds',
            'KB query duration in seconds',
            ['result'],
            registry=self.registry,
            buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0)
        )

        self.kb_save_duration = Histogram(
            'gift_genie_kb_save_duration_seconds',
            'KB save operation duration in seconds',
            ['backend'],  # json, sqlite
            registry=self.registry,
            buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
        )

        self.kb_load_duration = Histogram(
            'gift_genie_kb_load_duration_seconds',
            'KB load operation duration in seconds',
            ['backend'],
            registry=self.registry,
            buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
        )

        self.kb_learning_events_total = Counter(
            'gift_genie_kb_learning_events_total',
            'Total KB learning events',
            ['event_type'],  # pattern_learned, pattern_updated, feedback_positive, feedback_negative
            registry=self.registry
        )

        self.kb_confidence_score = Histogram(
            'gift_genie_kb_confidence_score',
            'KB confidence scores for suggestions',
            registry=self.registry,
            buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )

        self.kb_hit_rate = Gauge(
            'gift_genie_kb_hit_rate',
            'KB query hit rate (0-1)',
            registry=self.registry
        )

        self.kb_storage_size_bytes = Gauge(
            'gift_genie_kb_storage_size_bytes',
            'KB storage size in bytes',
            ['backend'],
            registry=self.registry
        )

        self.kb_errors_total = Counter(
            'gift_genie_kb_errors_total',
            'Total KB errors',
            ['operation'],  # save, load, query, learn
            registry=self.registry
        )

        # Sample Data Enrichment metrics (PHASE 8.1)
        self.sample_data_fetch_total = Counter(
            'gift_genie_sample_data_fetch_total',
            'Total sample data fetch operations',
            ['status'],  # success, failure
            registry=self.registry
        )

        self.sample_data_fetch_duration = Histogram(
            'gift_genie_sample_data_fetch_duration_seconds',
            'Sample data fetch duration in seconds',
            registry=self.registry,
            buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0)
        )

        self.sample_data_endpoints_attempted = Counter(
            'gift_genie_sample_data_endpoints_attempted_total',
            'Total endpoints attempted for sampling',
            ['api_platform'],
            registry=self.registry
        )

        self.sample_data_endpoints_successful = Counter(
            'gift_genie_sample_data_endpoints_successful_total',
            'Total endpoints successfully sampled',
            ['api_platform'],
            registry=self.registry
        )

        self.sample_data_samples_fetched = Counter(
            'gift_genie_sample_data_samples_fetched_total',
            'Total data samples fetched',
            ['api_platform'],
            registry=self.registry
        )

        self.sample_data_unique_fields = Gauge(
            'gift_genie_sample_data_unique_fields_discovered',
            'Number of unique fields discovered in sample data',
            ['api_platform'],
            registry=self.registry
        )

        self.sample_data_quality_score = Histogram(
            'gift_genie_sample_data_quality_score',
            'Sample data quality score (0-1)',
            ['api_platform'],
            registry=self.registry,
            buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )

    def set_app_info(self, version: str, environment: str, instance: str):
        """Set application information."""
        if not self.enabled:
            return

        self.app_info.info({
            'version': version,
            'environment': environment,
            'instance': instance
        })

    # HTTP request decorators and context managers
    @contextmanager
    def http_request_timer(self, method: str, endpoint: str):
        """Context manager for timing HTTP requests."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.http_request_duration.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration)

    def record_http_request(self, method: str, endpoint: str, status_code: int):
        """Record HTTP request."""
        if not self.enabled:
            return

        self.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status_code=str(status_code)
        ).inc()

    # Adapter metrics
    @contextmanager
    def adapter_request_timer(self, platform: str, operation: str):
        """Context manager for timing adapter requests."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.adapter_request_duration.labels(
                platform=platform,
                operation=operation
            ).observe(duration)

    def record_adapter_request(self, platform: str, operation: str, status: str):
        """Record adapter request."""
        if not self.enabled:
            return

        self.adapter_requests_total.labels(
            platform=platform,
            operation=operation,
            status=status
        ).inc()

    def record_adapter_rate_limit(self, platform: str):
        """Record adapter rate limit hit."""
        if not self.enabled:
            return

        self.adapter_rate_limit_hits.labels(platform=platform).inc()

    def set_circuit_breaker_state(self, platform: str, state: str):
        """Set circuit breaker state."""
        if not self.enabled:
            return

        state_values = {"CLOSED": 0, "OPEN": 1, "HALF_OPEN": 2}
        self.adapter_circuit_breaker_state.labels(platform=platform).set(
            state_values.get(state, 0)
        )

    # Search metrics
    @contextmanager
    def search_timer(self, platform: str):
        """Context manager for timing search requests."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.search_duration.labels(platform=platform).observe(duration)

    def record_search_request(self, platform: str, query_type: str, results_count: int):
        """Record search request."""
        if not self.enabled:
            return

        self.search_requests_total.labels(
            platform=platform,
            query_type=query_type
        ).inc()

        self.search_results_count.labels(platform=platform).observe(results_count)

    # Ontology metrics
    @contextmanager
    def ontology_generation_timer(self, platform: str):
        """Context manager for timing ontology generation."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.ontology_generation_duration.labels(platform=platform).observe(duration)

    def record_ontology_generation(self, platform: str, concepts_count: int, quality_score: float):
        """Record ontology generation."""
        if not self.enabled:
            return

        self.ontology_concepts_generated.labels(platform=platform).observe(concepts_count)
        self.ontology_quality_score.labels(platform=platform).observe(quality_score)

    # Cache metrics
    def record_cache_operation(self, operation: str, cache_type: str, status: str):
        """Record cache operation."""
        if not self.enabled:
            return

        self.cache_operations_total.labels(
            operation=operation,
            cache_type=cache_type,
            status=status
        ).inc()

    def update_cache_hit_rate(self, cache_type: str, hit_rate: float):
        """Update cache hit rate."""
        if not self.enabled:
            return

        self.cache_hit_rate.labels(cache_type=cache_type).set(hit_rate)

    def update_cache_size(self, cache_type: str, size_bytes: int):
        """Update cache size."""
        if not self.enabled:
            return

        self.cache_size.labels(cache_type=cache_type).set(size_bytes)

    # LLM metrics
    @contextmanager
    def llm_request_timer(self, provider: str, operation: str):
        """Context manager for timing LLM requests."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.llm_request_duration.labels(
                provider=provider,
                operation=operation
            ).observe(duration)

    def record_llm_request(self, provider: str, model: str, operation: str, status: str):
        """Record LLM request."""
        if not self.enabled:
            return

        self.llm_requests_total.labels(
            provider=provider,
            model=model,
            operation=operation,
            status=status
        ).inc()

    def record_llm_tokens(self, provider: str, model: str, token_type: str, count: int):
        """Record LLM token usage."""
        if not self.enabled:
            return

        self.llm_tokens_used.labels(
            provider=provider,
            model=model,
            token_type=token_type
        ).inc(count)

    def update_llm_cache_hit_rate(self, provider: str, hit_rate: float):
        """Update LLM cache hit rate."""
        if not self.enabled:
            return

        self.llm_cache_hit_rate.labels(provider=provider).set(hit_rate)

    # Database metrics
    def update_db_connections(self, active_connections: int):
        """Update active database connections."""
        if not self.enabled:
            return

        self.db_connections_active.set(active_connections)

    @contextmanager
    def db_query_timer(self, operation: str):
        """Context manager for timing database queries."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.db_query_duration.labels(operation=operation).observe(duration)

    def record_db_query(self, operation: str, status: str):
        """Record database query."""
        if not self.enabled:
            return

        self.db_queries_total.labels(
            operation=operation,
            status=status
        ).inc()

    # Business metrics
    def record_recommendation(self, platform: str, quality_tier: str):
        """Record recommendation generation."""
        if not self.enabled:
            return

        self.recommendations_generated.labels(
            platform=platform,
            quality_tier=quality_tier
        ).inc()

    def record_user_interaction(self, interaction_type: str, session_type: str):
        """Record user interaction."""
        if not self.enabled:
            return

        self.user_interactions.labels(
            interaction_type=interaction_type,
            session_type=session_type
        ).inc()

    def record_personalization_score(self, user_segment: str, score: float):
        """Record personalization effectiveness score."""
        if not self.enabled:
            return

        self.personalization_score.labels(user_segment=user_segment).observe(score)

    # System health metrics
    def update_system_metrics(self, cpu_percent: float, memory_bytes: int, disk_usage: Dict[str, int]):
        """Update system health metrics."""
        if not self.enabled:
            return

        self.system_cpu_usage.set(cpu_percent)
        self.system_memory_usage.set(memory_bytes)

        for mount_point, usage_bytes in disk_usage.items():
            self.system_disk_usage.labels(mount_point=mount_point).set(usage_bytes)

    # Knowledge Base metrics (PHASE 4.5)
    def update_kb_entries_count(self, count: int):
        """Update total KB entries count."""
        if not self.enabled:
            return
        self.kb_entries_total.set(count)

    @contextmanager
    def kb_query_timer(self, result: str):
        """Context manager for timing KB queries."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.kb_query_duration.labels(result=result).observe(duration)

    def record_kb_query(self, result: str):
        """Record KB query."""
        if not self.enabled:
            return
        self.kb_queries_total.labels(result=result).inc()

    @contextmanager
    def kb_save_timer(self, backend: str):
        """Context manager for timing KB save operations."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.kb_save_duration.labels(backend=backend).observe(duration)

    @contextmanager
    def kb_load_timer(self, backend: str):
        """Context manager for timing KB load operations."""
        if not self.enabled:
            yield
            return

        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.kb_load_duration.labels(backend=backend).observe(duration)

    def record_kb_learning_event(self, event_type: str):
        """Record KB learning event."""
        if not self.enabled:
            return
        self.kb_learning_events_total.labels(event_type=event_type).inc()

    def record_kb_confidence(self, confidence: float):
        """Record KB confidence score."""
        if not self.enabled:
            return
        self.kb_confidence_score.observe(confidence)

    def update_kb_hit_rate(self, hit_rate: float):
        """Update KB hit rate."""
        if not self.enabled:
            return
        self.kb_hit_rate.set(hit_rate)

    def update_kb_storage_size(self, backend: str, size_bytes: int):
        """Update KB storage size."""
        if not self.enabled:
            return
        self.kb_storage_size_bytes.labels(backend=backend).set(size_bytes)

    def record_kb_error(self, operation: str):
        """Record KB error."""
        if not self.enabled:
            return
        self.kb_errors_total.labels(operation=operation).inc()

    # Sample Data Enrichment methods (PHASE 8.1)
    def record_sample_data_fetch(self, status: str, duration: float):
        """Record sample data fetch operation."""
        if not self.enabled:
            return
        self.sample_data_fetch_total.labels(status=status).inc()
        self.sample_data_fetch_duration.observe(duration)

    def record_sample_data_endpoints(self, api_platform: str, attempted: int, successful: int):
        """Record sample data endpoint statistics."""
        if not self.enabled:
            return
        self.sample_data_endpoints_attempted.labels(api_platform=api_platform).inc(attempted)
        self.sample_data_endpoints_successful.labels(api_platform=api_platform).inc(successful)

    def record_sample_data_samples(self, api_platform: str, count: int):
        """Record number of samples fetched."""
        if not self.enabled:
            return
        self.sample_data_samples_fetched.labels(api_platform=api_platform).inc(count)

    def update_sample_data_unique_fields(self, api_platform: str, count: int):
        """Update unique fields discovered."""
        if not self.enabled:
            return
        self.sample_data_unique_fields.labels(api_platform=api_platform).set(count)

    def record_sample_data_quality(self, api_platform: str, quality: float):
        """Record sample data quality score."""
        if not self.enabled:
            return
        self.sample_data_quality_score.labels(api_platform=api_platform).observe(quality)

    def get_metrics(self) -> str:
        """Get metrics in Prometheus format."""
        if not self.enabled:
            return ""

        return generate_latest(self.registry).decode('utf-8')

    def get_content_type(self) -> str:
        """Get Prometheus content type."""
        return CONTENT_TYPE_LATEST


# Global metrics instance
_metrics_registry: Optional[MetricsRegistry] = None


def get_metrics_registry() -> MetricsRegistry:
    """Get global metrics registry."""
    global _metrics_registry
    if _metrics_registry is None:
        _metrics_registry = MetricsRegistry()
    return _metrics_registry


def init_metrics(app_version: str, environment: str, instance: str):
    """Initialize metrics with application info."""
    registry = get_metrics_registry()
    registry.set_app_info(app_version, environment, instance)
    return registry


# Decorator functions for common metrics
def track_adapter_request(platform: str, operation: str):
    """Decorator to track adapter requests."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            metrics = get_metrics_registry()
            with metrics.adapter_request_timer(platform, operation):
                try:
                    result = await func(*args, **kwargs)
                    metrics.record_adapter_request(platform, operation, "success")
                    return result
                except Exception as e:
                    metrics.record_adapter_request(platform, operation, "error")
                    raise
        return wrapper
    return decorator


def track_search_request(platform: str, query_type: str = "general"):
    """Decorator to track search requests."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            metrics = get_metrics_registry()
            with metrics.search_timer(platform):
                try:
                    result = await func(*args, **kwargs)
                    results_count = len(result) if isinstance(result, list) else 1
                    metrics.record_search_request(platform, query_type, results_count)
                    return result
                except Exception:
                    metrics.record_search_request(platform, query_type, 0)
                    raise
        return wrapper
    return decorator


def track_llm_request(provider: str, operation: str, model: str = "unknown"):
    """Decorator to track LLM requests."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            metrics = get_metrics_registry()
            with metrics.llm_request_timer(provider, operation):
                try:
                    result = await func(*args, **kwargs)
                    metrics.record_llm_request(provider, model, operation, "success")
                    return result
                except Exception:
                    metrics.record_llm_request(provider, model, operation, "error")
                    raise
        return wrapper
    return decorator


# Helper updaters for adapter specifics
def update_graphql_cost(platform: str, percent: float) -> None:
    try:
        reg = get_metrics_registry()
        reg.adapter_graphql_cost_percent.labels(platform=platform).set(max(0.0, min(100.0, percent)))
    except Exception:
        pass


def inc_adapter_backoff(platform: str) -> None:
    try:
        reg = get_metrics_registry()
        reg.adapter_backoff_hits_total.labels(platform=platform).inc()
    except Exception:
        pass


def inc_adapter_failure(platform: str, code: str, fn: str) -> None:
    try:
        reg = get_metrics_registry()
        reg.adapter_failures_total.labels(platform=platform, code=code, fn=fn).inc()
    except Exception:
        pass


def update_service_up(service: str, up: bool) -> None:
    try:
        reg = get_metrics_registry()
        reg.service_up.labels(service=service).set(1 if up else 0)
    except Exception:
        pass


def update_sla_thresholds(hot_ms: float, cold_ms: float) -> None:
    try:
        reg = get_metrics_registry()
        reg.sla_threshold_ms.labels(type='hot').set(hot_ms)
        reg.sla_threshold_ms.labels(type='cold').set(cold_ms)
    except Exception:
        pass


__all__ = [
    "MetricsRegistry",
    "get_metrics_registry",
    "init_metrics",
    "track_adapter_request",
    "track_search_request",
    "track_llm_request",
    "update_graphql_cost",
    "inc_adapter_backoff",
    "inc_adapter_failure",
    "update_service_up",
    "update_sla_thresholds"
]
