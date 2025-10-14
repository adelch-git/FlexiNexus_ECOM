"""
Base configuration classes for modular configuration management.

This module provides the foundation for domain-specific configuration.
Production-ready with proper validation and environment handling.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """Core application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    app_name: str = "Curateur Cadeaux"
    app_version: str = "0.2.0"
    debug: bool = False
    environment: str = Field(default="local", alias="ENVIRONMENT")


class SecurityConfig(BaseSettings):
    """Security and CORS configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # CORS Security Configuration
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000",
        alias="CORS_ORIGINS",
        description="Comma-separated list of allowed origins"
    )
    cors_credentials: bool = Field(default=False, alias="CORS_CREDENTIALS")
    cors_methods: str = Field(default="GET,POST,PUT,DELETE,OPTIONS", alias="CORS_METHODS")
    cors_headers: str = Field(default="*", alias="CORS_HEADERS")

    # Rate Limiting Configuration
    rate_limit_ontology_generate: int = Field(default=10, ge=1, le=1000, alias="RATE_LIMIT_ONTOLOGY_GENERATE")
    rate_limit_ontology_window: int = Field(default=60, ge=1, le=3600, alias="RATE_LIMIT_ONTOLOGY_WINDOW")
    rate_limit_adapter_create: int = Field(default=5, ge=1, le=1000, alias="RATE_LIMIT_ADAPTER_CREATE")
    rate_limit_adapter_window: int = Field(default=60, ge=1, le=3600, alias="RATE_LIMIT_ADAPTER_WINDOW")
    rate_limit_hot_reload: int = Field(default=20, ge=1, le=1000, alias="RATE_LIMIT_HOT_RELOAD")
    rate_limit_hot_reload_window: int = Field(default=60, ge=1, le=3600, alias="RATE_LIMIT_HOT_RELOAD_WINDOW")
    rate_limit_universal_search: int = Field(default=100, ge=1, le=10000, alias="RATE_LIMIT_UNIVERSAL_SEARCH")
    rate_limit_universal_window: int = Field(default=60, ge=1, le=3600, alias="RATE_LIMIT_UNIVERSAL_WINDOW")
    rate_limit_admin_operations: int = Field(default=50, ge=1, le=1000, alias="RATE_LIMIT_ADMIN_OPERATIONS")
    rate_limit_admin_window: int = Field(default=60, ge=1, le=3600, alias="RATE_LIMIT_ADMIN_WINDOW")

    @computed_field
    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as list with environment-specific defaults."""
        # Note: This will need access to environment from main settings
        # For now, provide a basic implementation
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


class CacheConfig(BaseSettings):
    """Cache and Redis configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    redis_url: Optional[str] = Field(default=None, alias="REDIS_URL")
    redis_ssl: bool = Field(default=False, alias="REDIS_SSL")

    suggestions_cache_ttl_seconds: int = Field(default=1800, ge=60, alias="SUGGESTIONS_CACHE_TTL")
    paapi_cache_ttl_seconds: int = Field(default=8 * 3600, ge=300, alias="PAAPI_CACHE_TTL")
    category_cache_ttl_seconds: int = Field(default=24 * 3600, ge=60, alias="CATEGORY_CACHE_TTL")
    product_cache_ttl_seconds: int = Field(default=24 * 3600, ge=60, alias="PRODUCT_CACHE_TTL")
    price_cache_ttl_seconds: int = Field(default=15 * 60, ge=30, alias="PRICE_CACHE_TTL")
    hot_concepts_ttl_seconds: int = Field(default=24 * 3600, ge=300, alias="HOT_CONCEPTS_TTL_SECONDS")
    llm_cache_ttl_seconds: int = Field(default=900, ge=60, alias="LLM_CACHE_TTL_SECONDS")

    @computed_field
    @property
    def redis_enabled(self) -> bool:
        return bool(self.redis_url)


class MonitoringConfig(BaseSettings):
    """Monitoring and observability configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    enable_structured_logs: bool = Field(default=True, alias="ENABLE_STRUCTURED_LOGS")
    grafana_url: Optional[str] = Field(default=None, alias="GRAFANA_URL")

    # SLA thresholds (p95)
    sla_hot_p95_ms: int = Field(default=1000, alias="SLA_HOT_P95_MS")
    sla_cold_p95_ms: int = Field(default=2500, alias="SLA_COLD_P95_MS")

    # GDPR / logging redaction
    gdpr_mode: bool = Field(default=False, alias="GDPR_MODE")


class AdminConfig(BaseSettings):
    """Admin and management configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    enable_admin: bool = Field(default=False, alias="ENABLE_ADMIN")
    admin_token: Optional[str] = Field(default=None, alias="ADMIN_TOKEN")
    admin_jwks_url: Optional[str] = Field(default=None, alias="ADMIN_JWKS_URL")
    admin_jwt_issuer: Optional[str] = Field(default=None, alias="ADMIN_JWT_ISSUER")
    admin_jwt_audience: Optional[str] = Field(default=None, alias="ADMIN_JWT_AUDIENCE")
    admin_rate_limit_per_minute: int = Field(default=120, alias="ADMIN_RATE_LIMIT_PER_MINUTE")


__all__ = [
    "AppConfig",
    "SecurityConfig",
    "CacheConfig",
    "MonitoringConfig",
    "AdminConfig"
]