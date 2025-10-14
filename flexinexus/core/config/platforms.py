"""
Platform-specific configuration classes.

This module handles configuration for eBay, Shopify, Amazon, and other platforms.
Clean separation of concerns with proper validation.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class EbayConfig(BaseSettings):
    """eBay platform configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    ebay_env: Literal["sandbox", "prod"] = Field(default="sandbox", alias="EBAY_ENV")
    ebay_client_id: Optional[str] = Field(default=None, alias="EBAY_CLIENT_ID")
    ebay_client_secret: Optional[str] = Field(default=None, alias="EBAY_CLIENT_SECRET")

    @computed_field
    @property
    def ebay_enabled(self) -> bool:
        return bool(self.ebay_client_id and self.ebay_client_secret)


class ShopifyConfig(BaseSettings):
    """Shopify platform configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    shopify_shop_domain: Optional[str] = Field(default=None, alias="SHOPIFY_SHOP_DOMAIN")
    shopify_access_token: Optional[str] = Field(default=None, alias="SHOPIFY_ACCESS_TOKEN")
    shopify_api_version: str = Field(default="2024-10", alias="SHOPIFY_API_VERSION")
    shopify_webhook_secret: Optional[str] = Field(default=None, alias="SHOPIFY_WEBHOOK_SECRET")
    shopify_api_key: Optional[str] = Field(default=None, alias="SHOPIFY_API_KEY")
    shopify_api_secret: Optional[str] = Field(default=None, alias="SHOPIFY_API_SECRET")

    @computed_field
    @property
    def shopify_enabled(self) -> bool:
        return bool(self.shopify_shop_domain and self.shopify_access_token)


class AmazonConfig(BaseSettings):
    """Amazon PA-API configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    paapi_access_key: Optional[str] = Field(default=None, alias="PAAPI_ACCESS_KEY")
    paapi_secret: Optional[str] = Field(default=None, alias="PAAPI_SECRET")
    associate_tag: Optional[str] = Field(default=None, alias="ASSOCIATE_TAG")
    paapi_region: str = Field(default="eu-west-1", alias="PAAPI_REGION")
    paapi_host: str = Field(default="webservices.amazon.fr", alias="PAAPI_HOST")
    paapi_partner_type: str = Field(default="Associates", alias="PAAPI_PARTNER_TYPE")
    paapi_timeout_seconds: float = Field(default=6.0, alias="PAAPI_TIMEOUT_SECONDS")
    paapi_max_pages: int = Field(default=2, ge=1, le=10, alias="PAAPI_MAX_PAGES")
    paapi_backoff_factor: float = Field(default=1.5, alias="PAAPI_BACKOFF_FACTOR")

    @computed_field
    @property
    def paapi_enabled(self) -> bool:
        return bool(self.paapi_access_key and self.paapi_secret and self.associate_tag)


class LLMConfig(BaseSettings):
    """LLM (Large Language Model) configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    llm_provider: Optional[Literal["openai", "anthropic"]] = Field(default=None, alias="LLM_PROVIDER")
    llm_api_key: Optional[str] = Field(default=None, alias="LLM_API_KEY")
    llm_model: Optional[str] = Field(default=None, alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.1, ge=0.0, le=1.0, alias="LLM_TEMPERATURE")
    llm_max_retries: int = Field(default=1, ge=0, le=4, alias="LLM_MAX_RETRIES")

    @computed_field
    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_provider and self.llm_api_key)


class PlatformConfig(BaseSettings):
    """General platform routing configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    default_platform: Literal["amazon", "ebay", "shopify"] = Field(default="ebay", alias="DEFAULT_PLATFORM")
    catalog_platform: Literal["amazon", "ebay", "shopify"] = Field(default="amazon", alias="CATALOG_PLATFORM")
    delta_facets_platforms: list[str] = Field(
        default_factory=lambda: ["shopify"],
        alias="DELTA_FACETS_PLATFORMS"
    )


__all__ = [
    "EbayConfig",
    "ShopifyConfig",
    "AmazonConfig",
    "LLMConfig",
    "PlatformConfig"
]