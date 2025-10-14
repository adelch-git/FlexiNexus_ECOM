"""
Tests for eBay Inventory Mapping Wrapper - Week 2 Implementation.

Tests database models, CRUD operations, and GraphQL client.
"""

import os
import sys
import pytest
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

# Set environment variables before importing modules
os.environ["DEFAULT_PLATFORM"] = "ebay"
os.environ["EBAY_INVENTORY_EBAY_CLIENT_ID"] = "test_client_id"
os.environ["EBAY_INVENTORY_EBAY_CLIENT_SECRET"] = "test_client_secret"
os.environ["EBAY_INVENTORY_DATABASE_URL"] = "postgresql://test:test@localhost:5432/test_ebay_inventory"

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


# ============================================================================
# TEST DATABASE MODELS
# ============================================================================

def test_models_import():
    """Test that database models can be imported."""
    from flexinexus.wrappers.ebay_inventory.models import (
        Base,
        EbayInventoryItem,
        EbayMappingRecommendation,
        EbayPublishedMapping,
    )
    
    assert Base is not None
    assert EbayInventoryItem is not None
    assert EbayMappingRecommendation is not None
    assert EbayPublishedMapping is not None


def test_inventory_item_model():
    """Test EbayInventoryItem model creation."""
    from flexinexus.wrappers.ebay_inventory.models import EbayInventoryItem
    
    item = EbayInventoryItem(
        ebay_item_id="TEST123",
        title="Test Product",
        price=99.99,
        quantity=10,
        currency="USD",
        condition="NEW",
        status="ACTIVE"
    )
    
    assert item.ebay_item_id == "TEST123"
    assert item.title == "Test Product"
    assert item.price == 99.99
    assert item.quantity == 10
    assert item.currency == "USD"
    assert item.condition == "NEW"
    assert item.status == "ACTIVE"


def test_recommendation_model():
    """Test EbayMappingRecommendation model creation."""
    from flexinexus.wrappers.ebay_inventory.models import EbayMappingRecommendation
    
    recommendation = EbayMappingRecommendation(
        ebay_item_id="TEST123",
        target_marketplace="AMAZON",
        target_product_id="B08XYZ123",
        confidence_score=0.85,
        status="PENDING"
    )
    
    assert recommendation.ebay_item_id == "TEST123"
    assert recommendation.target_marketplace == "AMAZON"
    assert recommendation.target_product_id == "B08XYZ123"
    assert recommendation.confidence_score == 0.85
    assert recommendation.status == "PENDING"


def test_published_mapping_model():
    """Test EbayPublishedMapping model creation."""
    from flexinexus.wrappers.ebay_inventory.models import EbayPublishedMapping
    
    mapping = EbayPublishedMapping(
        mapping_id="MAP123",
        ebay_item_id="TEST123",
        target_marketplace="AMAZON",
        target_product_id="B08XYZ123",
        confidence_score=0.85,
        status="ACTIVE",
        sync_status="PENDING"
    )
    
    assert mapping.mapping_id == "MAP123"
    assert mapping.ebay_item_id == "TEST123"
    assert mapping.target_marketplace == "AMAZON"
    assert mapping.target_product_id == "B08XYZ123"
    assert mapping.confidence_score == 0.85
    assert mapping.status == "ACTIVE"
    assert mapping.sync_status == "PENDING"


# ============================================================================
# TEST DATABASE CONNECTION
# ============================================================================

def test_database_import():
    """Test that database module can be imported."""
    from flexinexus.wrappers.ebay_inventory.database import (
        get_engine,
        get_session_factory,
        get_db,
        get_db_session,
        init_db,
        check_database_health,
        get_database_stats,
    )
    
    assert get_engine is not None
    assert get_session_factory is not None
    assert get_db is not None
    assert get_db_session is not None
    assert init_db is not None
    assert check_database_health is not None
    assert get_database_stats is not None


# ============================================================================
# TEST CRUD OPERATIONS
# ============================================================================

def test_crud_import():
    """Test that CRUD operations can be imported."""
    from flexinexus.wrappers.ebay_inventory.crud import (
        create_inventory_item,
        get_inventory_item,
        get_inventory_items,
        update_inventory_item,
        delete_inventory_item,
        count_inventory_items,
        create_recommendation,
        get_recommendations,
        update_recommendation,
        create_published_mapping,
        get_published_mapping,
        get_published_mappings,
        update_published_mapping,
    )
    
    assert create_inventory_item is not None
    assert get_inventory_item is not None
    assert get_inventory_items is not None
    assert update_inventory_item is not None
    assert delete_inventory_item is not None
    assert count_inventory_items is not None
    assert create_recommendation is not None
    assert get_recommendations is not None
    assert update_recommendation is not None
    assert create_published_mapping is not None
    assert get_published_mapping is not None
    assert get_published_mappings is not None
    assert update_published_mapping is not None


# ============================================================================
# TEST GRAPHQL CLIENT
# ============================================================================

def test_graphql_client_import():
    """Test that GraphQL client can be imported."""
    from flexinexus.wrappers.ebay_inventory.ebay_graphql_client import (
        EbayInventoryMappingGraphQLClient,
        MappingRecommendation,
        MappingPreview,
        PublishResult,
        create_ebay_inventory_mapping_client,
    )
    
    assert EbayInventoryMappingGraphQLClient is not None
    assert MappingRecommendation is not None
    assert MappingPreview is not None
    assert PublishResult is not None
    assert create_ebay_inventory_mapping_client is not None


def test_mapping_recommendation_model():
    """Test MappingRecommendation Pydantic model."""
    from flexinexus.wrappers.ebay_inventory.ebay_graphql_client import MappingRecommendation
    
    recommendation = MappingRecommendation(
        ebay_item_id="TEST123",
        target_marketplace="AMAZON",
        target_product_id="B08XYZ123",
        target_product_title="Test Product",
        confidence_score=0.85,
        match_reasons=["Title match", "Category match"],
        warnings=["Price difference > 10%"],
        price_estimate=99.99,
        currency="USD"
    )
    
    assert recommendation.ebay_item_id == "TEST123"
    assert recommendation.target_marketplace == "AMAZON"
    assert recommendation.target_product_id == "B08XYZ123"
    assert recommendation.confidence_score == 0.85
    assert len(recommendation.match_reasons) == 2
    assert len(recommendation.warnings) == 1


def test_mapping_preview_model():
    """Test MappingPreview Pydantic model."""
    from flexinexus.wrappers.ebay_inventory.ebay_graphql_client import MappingPreview
    
    preview = MappingPreview(
        mapping_id="MAP123",
        ebay_item_id="TEST123",
        target_marketplace="AMAZON",
        target_product_id="B08XYZ123",
        changes=[{"field": "price", "old": 99.99, "new": 89.99}],
        warnings=["Price will be updated"],
        is_valid=True,
        validation_errors=[]
    )
    
    assert preview.mapping_id == "MAP123"
    assert preview.ebay_item_id == "TEST123"
    assert preview.is_valid is True
    assert len(preview.changes) == 1
    assert len(preview.validation_errors) == 0


def test_publish_result_model():
    """Test PublishResult Pydantic model."""
    from flexinexus.wrappers.ebay_inventory.ebay_graphql_client import PublishResult
    
    result = PublishResult(
        mapping_id="MAP123",
        success=True,
        status="PUBLISHED",
        sync_enabled=True,
        errors=[],
        warnings=[]
    )
    
    assert result.mapping_id == "MAP123"
    assert result.success is True
    assert result.status == "PUBLISHED"
    assert result.sync_enabled is True
    assert len(result.errors) == 0


# ============================================================================
# TEST PACKAGE EXPORTS
# ============================================================================

def test_package_exports():
    """Test that all Week 2 components are exported from package."""
    from flexinexus.wrappers.ebay_inventory import (
        # Database Models
        Base,
        EbayInventoryItem,
        EbayMappingRecommendation,
        EbayPublishedMapping,
        # Database Connection
        get_engine,
        get_db,
        init_db,
        # CRUD Operations
        create_inventory_item,
        get_inventory_items,
        create_recommendation,
        create_published_mapping,
        # eBay API Client
        EbayInventoryMappingGraphQLClient,
        MappingRecommendation,
        MappingPreview,
        PublishResult,
        create_ebay_inventory_mapping_client,
    )
    
    # Verify all exports are not None
    assert Base is not None
    assert EbayInventoryItem is not None
    assert EbayMappingRecommendation is not None
    assert EbayPublishedMapping is not None
    assert get_engine is not None
    assert get_db is not None
    assert init_db is not None
    assert create_inventory_item is not None
    assert get_inventory_items is not None
    assert create_recommendation is not None
    assert create_published_mapping is not None
    assert EbayInventoryMappingGraphQLClient is not None
    assert MappingRecommendation is not None
    assert MappingPreview is not None
    assert PublishResult is not None
    assert create_ebay_inventory_mapping_client is not None


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

