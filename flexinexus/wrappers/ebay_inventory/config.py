"""
eBay Inventory Mapping Wrapper - Configuration Management.

Environment-based configuration using Pydantic Settings.
Follows FlexiNexus Core configuration patterns.

Security: All credentials loaded from environment variables.
No hardcoded secrets, no defaults for sensitive values.
"""

from __future__ import annotations

import logging
from typing import Literal, Optional
from pathlib import Path

from pydantic import Field, field_validator, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("app.wrappers.ebay_inventory.config")

# ============================================================================
# CONFIGURATION CLASSES
# ============================================================================

class EbayInventoryConfig(BaseSettings):
    """
    eBay Inventory Mapping Wrapper Configuration.
    
    All settings loaded from environment variables with EBAY_INVENTORY_ prefix.
    Example: EBAY_INVENTORY_CLIENT_ID, EBAY_INVENTORY_DATABASE_URL
    
    Security:
    - No hardcoded credentials
    - Sensitive values must be provided via environment
    - Clear error messages for missing configuration
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="EBAY_INVENTORY_",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )
    
    # ========================================================================
    # eBay API Credentials (REQUIRED)
    # ========================================================================
    
    ebay_client_id: str = Field(
        ...,
        description="eBay Application Client ID (required)",
        min_length=1
    )
    
    ebay_client_secret: str = Field(
        ...,
        description="eBay Application Client Secret (required)",
        min_length=1
    )
    
    ebay_environment: Literal["sandbox", "production"] = Field(
        default="sandbox",
        description="eBay API environment (sandbox or production)"
    )
    
    ebay_redirect_uri: str = Field(
        default="http://localhost:8000/api/ebay-inventory/oauth/callback",
        description="OAuth redirect URI for eBay authorization"
    )
    
    ebay_scopes: list[str] = Field(
        default_factory=lambda: [
            "https://api.ebay.com/oauth/api_scope",
            "https://api.ebay.com/oauth/api_scope/sell.inventory",
            "https://api.ebay.com/oauth/api_scope/sell.inventory.readonly",
            "https://api.ebay.com/oauth/api_scope/buy.browse.readonly",
        ],
        description="eBay OAuth scopes required for inventory mapping"
    )
    
    # ========================================================================
    # Database Configuration (REQUIRED)
    # ========================================================================
    
    database_url: str = Field(
        ...,
        description="PostgreSQL database URL (required)",
        min_length=1
    )
    
    database_pool_size: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Database connection pool size"
    )
    
    database_max_overflow: int = Field(
        default=20,
        ge=0,
        le=100,
        description="Maximum overflow connections"
    )
    
    database_pool_timeout: int = Field(
        default=30,
        ge=1,
        le=300,
        description="Connection pool timeout (seconds)"
    )
    
    database_echo: bool = Field(
        default=False,
        description="Enable SQLAlchemy query logging (debug only)"
    )
    
    # ========================================================================
    # Redis Cache Configuration (OPTIONAL)
    # ========================================================================
    
    redis_url: Optional[str] = Field(
        default=None,
        description="Redis URL for caching (optional)"
    )
    
    redis_ssl: bool = Field(
        default=False,
        description="Enable SSL for Redis connection"
    )
    
    cache_ttl_seconds: int = Field(
        default=1800,
        ge=60,
        le=86400,
        description="Cache TTL in seconds (default: 30 minutes)"
    )

    cache_ttl_recommendations: int = Field(
        default=1800,
        ge=60,
        le=86400,
        description="Cache TTL for recommendations (seconds, default: 30 min)"
    )

    cache_ttl_ebay_items: int = Field(
        default=900,
        ge=60,
        le=86400,
        description="Cache TTL for eBay item data (seconds, default: 15 min)"
    )

    cache_ttl_candidates: int = Field(
        default=600,
        ge=60,
        le=86400,
        description="Cache TTL for candidate products (seconds, default: 10 min)"
    )
    
    # ========================================================================
    # AI/ML Configuration
    # ========================================================================
    
    min_confidence_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold for recommendations"
    )
    
    max_recommendations: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum number of recommendations to return"
    )
    
    consensus_weight_deterministic: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Weight for deterministic rules in consensus engine"
    )
    
    consensus_weight_llm: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Weight for LLM in consensus engine"
    )
    
    consensus_weight_neural: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Weight for neural network in consensus engine (intentionally disabled)"
    )
    
    # ========================================================================
    # API Rate Limiting
    # ========================================================================
    
    rate_limit_recommend_per_minute: int = Field(
        default=30,
        ge=1,
        le=1000,
        description="Rate limit for /recommend endpoint (requests per minute)"
    )
    
    rate_limit_preview_per_minute: int = Field(
        default=60,
        ge=1,
        le=1000,
        description="Rate limit for /preview endpoint (requests per minute)"
    )
    
    rate_limit_publish_per_minute: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Rate limit for /publish endpoint (requests per minute)"
    )
    
    # ========================================================================
    # Feature Flags
    # ========================================================================
    
    enable_real_time_sync: bool = Field(
        default=False,
        description="Enable real-time inventory sync (future feature)"
    )
    
    enable_batch_processing: bool = Field(
        default=True,
        description="Enable batch processing for bulk operations"
    )
    
    enable_analytics: bool = Field(
        default=True,
        description="Enable analytics and metrics collection"
    )
    
    # ========================================================================
    # Observability
    # ========================================================================
    
    enable_structured_logs: bool = Field(
        default=True,
        description="Enable structured JSON logging"
    )
    
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level"
    )
    
    enable_tracing: bool = Field(
        default=True,
        description="Enable OpenTelemetry tracing"
    )
    
    # ========================================================================
    # Computed Properties
    # ========================================================================
    
    @computed_field
    @property
    def redis_enabled(self) -> bool:
        """Check if Redis is configured."""
        return bool(self.redis_url)
    
    @computed_field
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ebay_environment == "production"
    
    @computed_field
    @property
    def ebay_oauth_url(self) -> str:
        """Get eBay OAuth URL based on environment."""
        if self.is_production:
            return "https://api.ebay.com/identity/v1/oauth2/token"
        return "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
    
    @computed_field
    @property
    def ebay_api_base_url(self) -> str:
        """Get eBay API base URL based on environment."""
        if self.is_production:
            return "https://api.ebay.com"
        return "https://api.sandbox.ebay.com"
    
    # ========================================================================
    # Validators
    # ========================================================================
    
    @field_validator("consensus_weight_deterministic", "consensus_weight_llm", "consensus_weight_neural")
    @classmethod
    def validate_consensus_weights(cls, v: float, info) -> float:
        """Validate consensus weights sum to 1.0."""
        # Note: This validator runs per-field, so we can't validate the sum here
        # The sum validation happens in validate_config() below
        return v
    
    def validate_config(self) -> list[str]:
        """
        Validate configuration and return list of issues.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        issues = []
        
        # Validate consensus weights sum to 1.0
        total_weight = (
            self.consensus_weight_deterministic +
            self.consensus_weight_llm +
            self.consensus_weight_neural
        )
        if abs(total_weight - 1.0) > 0.01:
            issues.append(
                f"Consensus weights must sum to 1.0 (current: {total_weight:.2f})"
            )
        
        # Validate production environment
        if self.is_production:
            if "localhost" in self.ebay_redirect_uri:
                issues.append(
                    "Production environment should not use localhost redirect URI"
                )
            if self.database_echo:
                issues.append(
                    "Database query logging should be disabled in production"
                )
        
        # Validate database URL format
        if not self.database_url.startswith(("postgresql://", "postgresql+asyncpg://")):
            issues.append(
                "Database URL must be PostgreSQL (postgresql:// or postgresql+asyncpg://)"
            )
        
        return issues

# ============================================================================
# GLOBAL CONFIGURATION INSTANCE
# ============================================================================

_config_instance: Optional[EbayInventoryConfig] = None

def get_ebay_inventory_config() -> EbayInventoryConfig:
    """
    Get eBay Inventory configuration instance (singleton).
    
    Validates configuration on first load and caches the instance.
    
    Returns:
        EbayInventoryConfig instance
        
    Raises:
        ValueError: If configuration is invalid
    """
    global _config_instance
    
    if _config_instance is None:
        try:
            _config_instance = EbayInventoryConfig()
            
            # Validate configuration
            issues = _config_instance.validate_config()
            if issues:
                logger.warning(
                    f"Configuration validation issues:\n" +
                    "\n".join(f"  - {issue}" for issue in issues)
                )
            
            logger.info(
                f"eBay Inventory configuration loaded: "
                f"environment={_config_instance.ebay_environment}, "
                f"redis_enabled={_config_instance.redis_enabled}"
            )
            
        except Exception as e:
            logger.error(f"Failed to load eBay Inventory configuration: {e}")
            raise ValueError(
                f"Invalid eBay Inventory configuration: {e}\n"
                "Please check your environment variables (EBAY_INVENTORY_* prefix)"
            ) from e
    
    return _config_instance

__all__ = ["EbayInventoryConfig", "get_ebay_inventory_config"]

