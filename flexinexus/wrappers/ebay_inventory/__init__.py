"""
eBay Inventory Mapping Wrapper - FlexiNexus Commercial Product.

AI-powered inventory mapping for eBay sellers:
- Intelligent product mapping across marketplaces
- AI-powered recommendations (FlexiNexus Core + E-commerce Pack)
- Real-time preview and validation
- Production-ready publishing
- OAuth 2.0 authentication
- Comprehensive analytics

Week 4 Enhancements:
- Two-level caching (L1: Memory + L2: Redis)
- Rate limiting (30/60/10 req/min per endpoint)
- Prometheus metrics and monitoring
- Performance optimization

Architecture: Wrapper → E-commerce Pack → FlexiNexus Core
Status: Production-ready (Weeks 1-4 implementation complete)
"""

# Configuration
from .config import EbayInventoryConfig, get_ebay_inventory_config

# Database Models
from .models import (
    Base,
    EbayInventoryItem,
    EbayMappingRecommendation,
    EbayPublishedMapping,
)

# Database Connection
from .database import (
    get_engine,
    get_session_factory,
    get_db,
    get_db_session,
    init_db,
    drop_db,
    check_database_health,
    get_database_stats,
    close_database,
)

# CRUD Operations
from .crud import (
    # Inventory Item CRUD
    create_inventory_item,
    get_inventory_item,
    get_inventory_items,
    update_inventory_item,
    delete_inventory_item,
    count_inventory_items,
    # Recommendation CRUD
    create_recommendation,
    get_recommendations,
    update_recommendation,
    # Published Mapping CRUD
    create_published_mapping,
    get_published_mapping,
    get_published_mappings,
    update_published_mapping,
)

# eBay API Client
from .ebay_graphql_client import (
    EbayInventoryMappingGraphQLClient,
    MappingRecommendation,
    MappingPreview,
    PublishResult,
    create_ebay_inventory_mapping_client,
)

# Recommendation Engine (Week 3)
from .recommendation_engine import (
    EbayMappingRecommendationEngine,
    ProductMatch,
    MappingRecommendationResult,
    get_ebay_recommendation_engine,
)

# Recommendation Service (Week 3)
from .recommendation_service import (
    RecommendationService,
    get_recommendation_service,
)

# Caching (Week 4)
from .cache import (
    EbayInventoryCache,
    get_ebay_inventory_cache,
)

# Rate Limiting (Week 4)
from .rate_limiting import (
    rate_limit_ebay_endpoint,
    RATE_LIMITS,
    RateLimitStats,
    get_rate_limit_stats,
    check_rate_limiter_health,
)

# Metrics (Week 4)
from .metrics import (
    EbayInventoryMetrics,
    get_ebay_inventory_metrics,
)

# Router (imported last to avoid circular dependencies)
from .inventory_mapping_router import router as inventory_mapping_router

__all__ = [
    # Router
    "inventory_mapping_router",
    # Configuration
    "EbayInventoryConfig",
    "get_ebay_inventory_config",
    # Database Models
    "Base",
    "EbayInventoryItem",
    "EbayMappingRecommendation",
    "EbayPublishedMapping",
    # Database Connection
    "get_engine",
    "get_session_factory",
    "get_db",
    "get_db_session",
    "init_db",
    "drop_db",
    "check_database_health",
    "get_database_stats",
    "close_database",
    # CRUD Operations
    "create_inventory_item",
    "get_inventory_item",
    "get_inventory_items",
    "update_inventory_item",
    "delete_inventory_item",
    "count_inventory_items",
    "create_recommendation",
    "get_recommendations",
    "update_recommendation",
    "create_published_mapping",
    "get_published_mapping",
    "get_published_mappings",
    "update_published_mapping",
    # eBay API Client
    "EbayInventoryMappingGraphQLClient",
    "MappingRecommendation",
    "MappingPreview",
    "PublishResult",
    "create_ebay_inventory_mapping_client",
    # Recommendation Engine (Week 3)
    "EbayMappingRecommendationEngine",
    "ProductMatch",
    "MappingRecommendationResult",
    "get_ebay_recommendation_engine",
    # Recommendation Service (Week 3)
    "RecommendationService",
    "get_recommendation_service",
    # Caching (Week 4)
    "EbayInventoryCache",
    "get_ebay_inventory_cache",
    # Rate Limiting (Week 4)
    "rate_limit_ebay_endpoint",
    "RATE_LIMITS",
    "RateLimitStats",
    "get_rate_limit_stats",
    "check_rate_limiter_health",
    # Metrics (Week 4)
    "EbayInventoryMetrics",
    "get_ebay_inventory_metrics",
]

