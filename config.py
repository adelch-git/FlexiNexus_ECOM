from __future__ import annotations

import logging
import sys
from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field, ValidationError, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger("app.config")


class Settings(BaseSettings):
    """Application configuration driven by environment variables."""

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

    ontology_dir: Optional[str] = Field(default=None, alias="ONTOLOGY_DIR")
    generated_dir: Optional[str] = Field(default="generated", alias="GENERATED_DIR")

    redis_url: Optional[str] = Field(default=None, alias="REDIS_URL")
    redis_ssl: bool = Field(default=False, alias="REDIS_SSL")
    suggestions_cache_ttl_seconds: int = Field(default=1800, ge=60, alias="SUGGESTIONS_CACHE_TTL")
    paapi_cache_ttl_seconds: int = Field(default=8 * 3600, ge=300, alias="PAAPI_CACHE_TTL")

    paapi_access_key: Optional[str] = Field(default=None, alias="PAAPI_ACCESS_KEY")
    paapi_secret: Optional[str] = Field(default=None, alias="PAAPI_SECRET")
    associate_tag: Optional[str] = Field(default=None, alias="ASSOCIATE_TAG")
    paapi_region: str = Field(default="eu-west-1", alias="PAAPI_REGION")
    paapi_host: str = Field(default="webservices.amazon.fr", alias="PAAPI_HOST")
    paapi_partner_type: str = Field(default="Associates", alias="PAAPI_PARTNER_TYPE")
    paapi_timeout_seconds: float = Field(default=6.0, alias="PAAPI_TIMEOUT_SECONDS")
    paapi_max_pages: int = Field(default=2, ge=1, le=10, alias="PAAPI_MAX_PAGES")
    paapi_backoff_factor: float = Field(default=1.5, alias="PAAPI_BACKOFF_FACTOR")

    llm_provider: Optional[Literal["openai", "anthropic"]] = Field(default=None, alias="LLM_PROVIDER")
    llm_api_key: Optional[str] = Field(default=None, alias="LLM_API_KEY")
    llm_model: Optional[str] = Field(default=None, alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.1, ge=0.0, le=1.0, alias="LLM_TEMPERATURE")
    llm_max_retries: int = Field(default=1, ge=0, le=4, alias="LLM_MAX_RETRIES")

    enable_admin: bool = Field(default=False, alias="ENABLE_ADMIN")
    enable_structured_logs: bool = Field(default=True, alias="ENABLE_STRUCTURED_LOGS")

    min_rating: float = Field(default=4.2, alias="MIN_RATING")
    min_reviews: int = Field(default=50, alias="MIN_REVIEWS")

    default_currency: str = "EUR"
    default_language: str = "fr"

    @computed_field
    @property
    def paapi_enabled(self) -> bool:
        return bool(self.paapi_access_key and self.paapi_secret and self.associate_tag)

    @computed_field
    @property
    def redis_enabled(self) -> bool:
        return bool(self.redis_url)

    @computed_field
    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_provider and self.llm_api_key)


def validate_settings(settings: Settings) -> Settings:
    if not settings.paapi_enabled:
        log.warning(
            "PA-API credentials incomplete. Amazon SearchItems is disabled; falling back to fixtures if available."
        )

    if settings.llm_provider and not settings.llm_api_key:
        log.warning(
            "LLM_PROVIDER is configured but LLM_API_KEY is missing. Falling back to heuristic slot extraction."
        )

    if not settings.redis_enabled:
        log.warning("REDIS_URL not set. Redis-backed caches are disabled; using in-process TTL caches only.")

    return settings


@lru_cache()
def get_settings() -> Settings:
    try:
        cfg = Settings()
    except ValidationError as exc:
        print(f"[CONFIG ERROR] {exc}", file=sys.stderr)
        raise
    return validate_settings(cfg)
