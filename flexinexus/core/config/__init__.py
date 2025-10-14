"""
Modular configuration management system.

This module provides a clean, maintainable configuration system with:
- Domain-specific configuration classes
- Proper validation and defaults
- Environment-specific handling
- Clean separation of concerns

Usage:
    from flexinexus.core.config import get_settings
    settings = get_settings()
"""

from __future__ import annotations

import logging
import sys
from functools import lru_cache
from typing import Any

from pydantic import ValidationError

from .base import AppConfig, SecurityConfig, CacheConfig, MonitoringConfig, AdminConfig
from .platforms import EbayConfig, ShopifyConfig, AmazonConfig, LLMConfig, PlatformConfig
from .business import (
    OntologyConfig,
    MLConfig,
    KnowledgeBaseConfig,
    QualityConfig,
    SchedulerConfig,
    CanaryConfig
)

logger = logging.getLogger("app.config")


class Settings:
    """
    Unified settings class that combines all modular configurations.

    This class provides a single interface to all configuration domains
    while maintaining clean separation of concerns internally.
    """

    def __init__(self):
        # Initialize all configuration domains
        self.app = AppConfig()
        self.security = SecurityConfig()
        self.cache = CacheConfig()
        self.monitoring = MonitoringConfig()
        self.admin = AdminConfig()

        # Platform configurations
        self.ebay = EbayConfig()
        self.shopify = ShopifyConfig()
        self.amazon = AmazonConfig()
        self.llm = LLMConfig()
        self.platforms = PlatformConfig()

        # Business configurations
        self.ontology = OntologyConfig()
        self.ml = MLConfig()
        self.kb = KnowledgeBaseConfig()
        self.quality = QualityConfig()
        self.scheduler = SchedulerConfig()
        self.canary = CanaryConfig()

    # Backward compatibility properties
    @property
    def app_name(self) -> str:
        return self.app.app_name

    @property
    def app_version(self) -> str:
        return self.app.app_version

    @property
    def debug(self) -> bool:
        return self.app.debug

    @property
    def environment(self) -> str:
        return self.app.environment

    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as list with environment-specific defaults."""
        if self.environment == "prod":
            # Production: restrictive origins only
            return [origin.strip() for origin in self.security.cors_origins.split(",") if origin.strip()]
        elif self.environment in ("dev", "staging"):
            # Dev/Staging: include common development origins
            base_origins = [origin.strip() for origin in self.security.cors_origins.split(",") if origin.strip()]
            dev_origins = [
                "http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000",
                "http://localhost:8080", "http://localhost:8000"
            ]
            # Deduplicate while preserving order
            return list(dict.fromkeys(base_origins + dev_origins))
        else:
            # Local: Allow common development origins
            return [
                "http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000",
                "http://localhost:8080", "http://localhost:8000"
            ]

    @property
    def cors_credentials(self) -> bool:
        return self.security.cors_credentials

    @property
    def cors_methods(self) -> str:
        return self.security.cors_methods

    @property
    def cors_headers(self) -> str:
        return self.security.cors_headers

    # Platform backward compatibility
    @property
    def default_platform(self) -> str:
        return self.platforms.default_platform

    @property
    def catalog_platform(self) -> str:
        return self.platforms.catalog_platform

    @property
    def ebay_env(self) -> str:
        return self.ebay.ebay_env

    @property
    def ebay_client_id(self) -> str:
        return self.ebay.ebay_client_id

    @property
    def ebay_client_secret(self) -> str:
        return self.ebay.ebay_client_secret

    @property
    def ebay_enabled(self) -> bool:
        return self.ebay.ebay_enabled

    @property
    def shopify_shop_domain(self) -> str:
        return self.shopify.shopify_shop_domain

    @property
    def shopify_access_token(self) -> str:
        return self.shopify.shopify_access_token

    @property
    def shopify_enabled(self) -> bool:
        return self.shopify.shopify_enabled

    @property
    def shopify_api_version(self) -> str:
        return self.shopify.shopify_api_version

    @property
    def paapi_enabled(self) -> bool:
        return self.amazon.paapi_enabled

    @property
    def paapi_access_key(self) -> str:
        return self.amazon.paapi_access_key

    @property
    def paapi_secret(self) -> str:
        return self.amazon.paapi_secret

    @property
    def associate_tag(self) -> str:
        return self.amazon.associate_tag

    @property
    def paapi_host(self) -> str:
        return self.amazon.paapi_host

    @property
    def paapi_region(self) -> str:
        return self.amazon.paapi_region

    @property
    def paapi_timeout_seconds(self) -> float:
        return self.amazon.paapi_timeout_seconds

    @property
    def llm_enabled(self) -> bool:
        return self.llm.llm_enabled

    @property
    def llm_provider(self) -> str:
        return self.llm.llm_provider

    @property
    def llm_api_key(self) -> str:
        return self.llm.llm_api_key

    @property
    def llm_model(self) -> str | None:
        return self.llm.llm_model

    @property
    def llm_temperature(self) -> float:
        return self.llm.llm_temperature

    @property
    def llm_max_retries(self) -> int:
        return self.llm.llm_max_retries

    @property
    def llm_cache_ttl_seconds(self) -> int:
        return self.cache.llm_cache_ttl_seconds

    # Cache backward compatibility
    @property
    def redis_url(self) -> str:
        return self.cache.redis_url

    @property
    def redis_enabled(self) -> bool:
        return self.cache.redis_enabled

    @property
    def redis_ssl(self) -> bool:
        return self.cache.redis_ssl

    # Ontology backward compatibility
    @property
    def ontology_dir(self) -> str:
        return self.ontology.ontology_dir

    @property
    def generated_dir(self) -> str:
        return self.ontology.generated_dir

    # Admin backward compatibility
    @property
    def enable_admin(self) -> bool:
        return self.admin.enable_admin

    # Quality backward compatibility
    @property
    def min_rating(self) -> float:
        return self.quality.min_rating

    @property
    def min_reviews(self) -> int:
        return self.quality.min_reviews

    @property
    def min_score(self) -> float:
        return self.quality.min_score

    # Scheduler backward compatibility
    @property
    def preheat_concepts(self) -> list[str]:
        return self.scheduler.preheat_concepts

    @property
    def preheat_top_n(self) -> int:
        return self.scheduler.preheat_top_n

    @property
    def preheat_cron(self) -> str:
        return self.scheduler.preheat_cron

    # Monitoring backward compatibility
    @property
    def enable_structured_logs(self) -> bool:
        return self.monitoring.enable_structured_logs

    @property
    def sla_hot_p95_ms(self) -> int:
        return self.monitoring.sla_hot_p95_ms

    @property
    def sla_cold_p95_ms(self) -> int:
        return self.monitoring.sla_cold_p95_ms

    @property
    def gdpr_mode(self) -> bool:
        return self.monitoring.gdpr_mode

    # Rate limiting backward compatibility
    @property
    def rate_limit_ontology_generate(self) -> int:
        return self.security.rate_limit_ontology_generate

    # Knowledge Base backward compatibility
    @property
    def kb_configured(self) -> bool:
        return self.kb.kb_configured


def _normalize_preheat_concepts(value: list[str] | str | None) -> list[str]:
    """Normalize preheat concepts from various input formats."""
    if isinstance(value, list):
        raw = value
    elif not value:
        raw = []
    else:
        raw = str(value).split(',')

    normalized: list[str] = []
    for item in raw:
        slug = str(item).strip()
        if not slug:
            continue
        normalized.append(slug)
    return list(dict.fromkeys(normalized))


def validate_settings(settings: Settings) -> Settings:
    """Validate and normalize settings."""
    # Normalize preheat concepts
    normalized_concepts = _normalize_preheat_concepts(settings.scheduler.preheat_concepts)
    if normalized_concepts != settings.scheduler.preheat_concepts:
        settings.scheduler.preheat_concepts = normalized_concepts

    # Set catalog_platform from default_platform if not set
    if not hasattr(settings.platforms, '_catalog_platform_set'):
        settings.platforms.catalog_platform = settings.platforms.default_platform

    # Validation warnings
    if settings.platforms.default_platform == "ebay" and not settings.ebay.ebay_enabled:
        logger.warning(
            "EBAY credentials missing; live Browse API calls will fail (env=%s).",
            settings.ebay.ebay_env,
        )

    if not settings.amazon.paapi_enabled:
        if settings.platforms.default_platform == "amazon":
            logger.warning(
                "PA-API credentials incomplete. Falling back to fixtures/simulated catalogue."
            )
        else:
            logger.debug(
                "PA-API credentials incomplete. Amazon catalogue will only be used if explicitly requested."
            )

    if settings.llm.llm_provider and not settings.llm.llm_api_key:
        logger.warning(
            "LLM_PROVIDER defined but LLM_API_KEY missing. Falling back to heuristic slot extraction."
        )

    if not settings.cache.redis_enabled:
        logger.warning(
            "REDIS_URL not set. Redis caches disabled; using in-process TTL caches only."
        )

    return settings


@lru_cache()
def get_settings() -> Settings:
    """Get validated settings instance (cached)."""
    try:
        settings = Settings()
        return validate_settings(settings)
    except ValidationError as exc:
        logger.error(f"Configuration validation error: {exc}")
        print(f"[CONFIG ERROR] {exc}", file=sys.stderr)
        raise


# Export for backward compatibility
__all__ = ["Settings", "get_settings"]