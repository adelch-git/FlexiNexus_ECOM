"""
Business logic configuration classes.

This module handles ontology, ML, knowledge base, and other business configurations.
Domain-specific with proper validation and defaults.
"""

from __future__ import annotations

from typing import Optional
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OntologyConfig(BaseSettings):
    """Ontology management configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    ontology_dir: Optional[str] = Field(default="ontology/amazon", alias="ONTOLOGY_DIR")
    generated_dir: Optional[str] = Field(default="generated/amazon", alias="GENERATED_DIR")
    ontology_base_dir: str = Field(default="ontology", alias="ONTOLOGY_BASE_DIR")
    ontology_platform_list: list[str] = Field(
        default_factory=lambda: ["ebay", "shopify", "amazon"],
        alias="ONTOLOGY_PLATFORM_LIST"
    )
    ontology_version: str = Field(default="v0.1", alias="ONTOLOGY_VERSION")
    ontology_min_coverage: float = Field(default=0.80, alias="ONTOLOGY_MIN_COVERAGE")
    ontology_max_concepts: int = Field(default=400, alias="ONTOLOGY_MAX_CONCEPTS")


class MLConfig(BaseSettings):
    """Machine Learning configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    builder_use_embeddings: bool = Field(default=True, alias="BUILDER_USE_EMBEDDINGS")
    builder_samples_per_category: int = Field(default=50, alias="BUILDER_SAMPLES_PER_CATEGORY")
    validation_sample_queries_per_concept: int = Field(default=5, alias="VALIDATION_SAMPLE_QUERIES_PER_CONCEPT")
    llm_validation_enabled: bool = Field(default=True, alias="LLM_VALIDATION_ENABLED")
    validation_empirical_real: bool = Field(default=False, alias="VALIDATION_EMPIRICAL_REAL")


class KnowledgeBaseConfig(BaseSettings):
    """Knowledge Base configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    kb_enabled: bool = Field(default=True, alias="KB_ENABLED")
    kb_storage_backend: str = Field(default="json", alias="KB_STORAGE_BACKEND")
    kb_storage_path: str = Field(default="data/knowledge_base", alias="KB_STORAGE_PATH")
    kb_auto_save_enabled: bool = Field(default=True, alias="KB_AUTO_SAVE_ENABLED")
    kb_auto_save_interval_seconds: int = Field(default=300, ge=60, alias="KB_AUTO_SAVE_INTERVAL_SECONDS")
    kb_min_confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0, alias="KB_MIN_CONFIDENCE_THRESHOLD")
    kb_promotion_threshold: int = Field(default=3, ge=1, alias="KB_PROMOTION_THRESHOLD")
    kb_learning_rate: float = Field(default=0.1, ge=0.01, le=1.0, alias="KB_LEARNING_RATE")
    kb_max_entries: int = Field(default=10000, ge=100, alias="KB_MAX_ENTRIES")

    @computed_field
    @property
    def kb_configured(self) -> bool:
        """Check if Knowledge Base is properly configured."""
        return self.kb_enabled


class QualityConfig(BaseSettings):
    """Quality and scoring configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    min_rating: float = Field(default=4.2, alias="MIN_RATING")
    min_reviews: int = Field(default=50, alias="MIN_REVIEWS")
    min_score: float = Field(default=2.5, alias="MIN_SCORE")

    default_currency: str = "EUR"
    default_language: str = "fr"
    fx_default_currency: str = Field(default="EUR", alias="FX_DEFAULT_CURRENCY")


class SchedulerConfig(BaseSettings):
    """Scheduler and background tasks configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    preheat_concepts: list[str] = Field(default_factory=list, alias="PREHEAT_CONCEPTS")
    preheat_top_n: int = Field(default=200, alias="PREHEAT_TOP_N")
    preheat_cron: str = Field(default="0 * * * *", alias="PREHEAT_CRON")

    # Pruner configuration
    pruner_ctr_thresholds: dict[str, float] = Field(
        default_factory=lambda: {"ebay": 0.03, "shopify": 0.04, "amazon": 0.05},
        alias="PRUNER_CTR_THRESHOLDS"
    )
    pruner_min_requests: int = Field(default=100, alias="PRUNER_MIN_REQUESTS")
    pruner_max_p95_ms: int = Field(default=3000, alias="PRUNER_MAX_P95_MS")
    pruner_cooldown_seconds: int = Field(default=2*24*3600, alias="PRUNER_COOLDOWN_SECONDS")
    weekly_refresh_percent: float = Field(default=0.10, alias="WEEKLY_REFRESH_PERCENT")


class CanaryConfig(BaseSettings):
    """Canary deployment configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    canary_auto_rollback_enabled: bool = Field(default=False, alias="CANARY_AUTO_ROLLBACK_ENABLED")
    canary_auto_rollback_platforms: list[str] = Field(
        default_factory=lambda: ["ebay"],
        alias="CANARY_AUTO_ROLLBACK_PLATFORMS"
    )
    canary_cooldown_seconds: int = Field(default=6 * 3600, alias="CANARY_COOLDOWN_SECONDS")
    deploy_mode: str = Field(default="stable", alias="DEPLOY_MODE")


__all__ = [
    "OntologyConfig",
    "MLConfig",
    "KnowledgeBaseConfig",
    "QualityConfig",
    "SchedulerConfig",
    "CanaryConfig"
]