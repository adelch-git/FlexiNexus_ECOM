"""
eBay Inventory Mapping - SQLAlchemy Database Models.

Production-ready database models for inventory items, recommendations, and mappings.
Uses SQLAlchemy 2.0+ patterns with proper indexes and JSON fields.

Architecture: Wrapper → Database Layer
Quality: Production-ready, comprehensive indexes, type safety
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    JSON,
    Index,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, validates

# ============================================================================
# BASE MODEL
# ============================================================================

Base = declarative_base()

# ============================================================================
# MODELS
# ============================================================================

class EbayInventoryItem(Base):
    """
    eBay inventory item model.
    
    Stores eBay product data for mapping and synchronization.
    """
    
    __tablename__ = "ebay_inventory_items"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # eBay identifiers
    ebay_item_id = Column(String(255), unique=True, nullable=False, index=True)
    sku = Column(String(255), index=True)
    
    # Product information
    title = Column(Text, nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    quantity = Column(Integer, nullable=False, default=0)
    condition = Column(String(50), default="NEW", nullable=False)
    
    # Categorization
    category = Column(String(255))
    category_id = Column(String(100))
    brand = Column(String(255))
    
    # Media
    image_url = Column(Text)
    image_urls = Column(JSON, default=list)  # List of image URLs
    
    # Product identifiers
    upc = Column(String(50))
    ean = Column(String(50))
    isbn = Column(String(50))
    mpn = Column(String(100))  # Manufacturer Part Number
    
    # Status and sync
    status = Column(
        String(50),
        default="ACTIVE",
        nullable=False,
        index=True
    )
    last_synced = Column(DateTime)
    sync_enabled = Column(Boolean, default=True, nullable=False)
    
    # Flexible metadata storage (use item_metadata to avoid SQLAlchemy reserved name)
    item_metadata = Column(JSON, default=dict)
    item_specifics = Column(JSON, default=dict)  # eBay item specifics
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint("price >= 0", name="check_price_positive"),
        CheckConstraint("quantity >= 0", name="check_quantity_positive"),
        CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE', 'DRAFT', 'ARCHIVED')",
            name="check_status_valid"
        ),
        CheckConstraint(
            "condition IN ('NEW', 'USED', 'REFURBISHED', 'FOR_PARTS')",
            name="check_condition_valid"
        ),
        Index("idx_ebay_items_status_created", "status", "created_at"),
        Index("idx_ebay_items_brand_category", "brand", "category"),
        Index("idx_ebay_items_last_synced", "last_synced"),
    )
    
    @validates("ebay_item_id")
    def validate_ebay_item_id(self, key, value):
        """Validate eBay item ID is not empty."""
        if not value or not value.strip():
            raise ValueError("eBay item ID cannot be empty")
        return value.strip()
    
    @validates("price")
    def validate_price(self, key, value):
        """Validate price is positive."""
        if value < 0:
            raise ValueError("Price must be positive")
        return value
    
    def __repr__(self):
        return f"<EbayInventoryItem(id={self.id}, ebay_item_id={self.ebay_item_id}, title={self.title[:50]})>"


class EbayMappingRecommendation(Base):
    """
    eBay mapping recommendation model.
    
    Stores AI-generated mapping recommendations for eBay items.
    """
    
    __tablename__ = "ebay_mapping_recommendations"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Source item
    ebay_item_id = Column(String(255), nullable=False, index=True)
    
    # Target marketplace and product
    target_marketplace = Column(String(50), nullable=False, index=True)
    target_product_id = Column(String(255), nullable=False)
    target_product_title = Column(Text)
    target_product_description = Column(Text)
    
    # Recommendation scoring
    confidence_score = Column(Float, nullable=False)
    match_score = Column(Float)  # Overall match quality
    price_similarity_score = Column(Float)
    title_similarity_score = Column(Float)
    category_similarity_score = Column(Float)
    
    # Match details
    match_reasons = Column(JSON, default=list)  # List of match reasons
    warnings = Column(JSON, default=list)  # List of warnings
    
    # Price information
    price_estimate = Column(Float)
    currency = Column(String(10), default="USD")
    price_difference_percent = Column(Float)
    
    # Product details
    availability_status = Column(String(50))
    product_identifiers = Column(JSON, default=dict)  # UPC, EAN, ISBN, etc.
    
    # Recommendation metadata
    recommendation_type = Column(
        String(50),
        default="AI_GENERATED",
        nullable=False
    )
    algorithm_version = Column(String(50))
    consensus_weights = Column(JSON, default=dict)  # Deterministic, LLM, Neural weights
    
    # Status
    status = Column(
        String(50),
        default="PENDING",
        nullable=False,
        index=True
    )
    reviewed_at = Column(DateTime)
    reviewed_by = Column(String(255))
    
    # Flexible metadata (use recommendation_metadata to avoid SQLAlchemy reserved name)
    recommendation_metadata = Column(JSON, default=dict)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="check_confidence_score_range"
        ),
        CheckConstraint(
            "status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'PUBLISHED')",
            name="check_recommendation_status_valid"
        ),
        Index(
            "idx_recommendations_item_marketplace",
            "ebay_item_id",
            "target_marketplace"
        ),
        Index(
            "idx_recommendations_confidence",
            "confidence_score"
        ),
        Index(
            "idx_recommendations_status_created",
            "status",
            "created_at"
        ),
    )
    
    @validates("confidence_score")
    def validate_confidence_score(self, key, value):
        """Validate confidence score is between 0 and 1."""
        if not 0 <= value <= 1:
            raise ValueError("Confidence score must be between 0 and 1")
        return value
    
    def __repr__(self):
        return (
            f"<EbayMappingRecommendation("
            f"id={self.id}, "
            f"ebay_item_id={self.ebay_item_id}, "
            f"target={self.target_marketplace}:{self.target_product_id}, "
            f"confidence={self.confidence_score:.2f})>"
        )


class EbayPublishedMapping(Base):
    """
    eBay published mapping model.
    
    Stores published inventory mappings between eBay and target marketplaces.
    """
    
    __tablename__ = "ebay_published_mappings"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Mapping identifier
    mapping_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Source item
    ebay_item_id = Column(String(255), nullable=False, index=True)
    
    # Target marketplace and product
    target_marketplace = Column(String(50), nullable=False, index=True)
    target_product_id = Column(String(255), nullable=False)
    
    # Mapping details
    confidence_score = Column(Float, nullable=False)
    mapping_type = Column(String(50), default="MANUAL", nullable=False)
    
    # Sync configuration
    sync_enabled = Column(Boolean, default=True, nullable=False)
    sync_frequency = Column(String(50), default="HOURLY")  # HOURLY, DAILY, MANUAL
    last_sync_at = Column(DateTime)
    next_sync_at = Column(DateTime)
    
    # Sync status
    sync_status = Column(
        String(50),
        default="PENDING",
        nullable=False,
        index=True
    )
    sync_error_count = Column(Integer, default=0, nullable=False)
    last_sync_error = Column(Text)
    
    # Publishing details
    published_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    published_by = Column(String(255))
    
    # Status
    status = Column(
        String(50),
        default="ACTIVE",
        nullable=False,
        index=True
    )
    deactivated_at = Column(DateTime)
    deactivated_by = Column(String(255))
    deactivation_reason = Column(Text)
    
    # Performance metrics
    total_syncs = Column(Integer, default=0, nullable=False)
    successful_syncs = Column(Integer, default=0, nullable=False)
    failed_syncs = Column(Integer, default=0, nullable=False)
    avg_sync_time_ms = Column(Float)
    
    # Flexible metadata (use mapping_metadata to avoid SQLAlchemy reserved name)
    mapping_metadata = Column(JSON, default=dict)
    sync_history = Column(JSON, default=list)  # Recent sync history
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="check_mapping_confidence_range"
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE', 'PAUSED', 'ERROR')",
            name="check_mapping_status_valid"
        ),
        CheckConstraint(
            "sync_status IN ('PENDING', 'SYNCING', 'SUCCESS', 'FAILED')",
            name="check_sync_status_valid"
        ),
        CheckConstraint(
            "sync_error_count >= 0",
            name="check_sync_error_count_positive"
        ),
        Index(
            "idx_mappings_item_marketplace",
            "ebay_item_id",
            "target_marketplace"
        ),
        Index(
            "idx_mappings_status_sync",
            "status",
            "sync_status"
        ),
        Index(
            "idx_mappings_next_sync",
            "next_sync_at"
        ),
        Index(
            "idx_mappings_published_at",
            "published_at"
        ),
    )
    
    @validates("confidence_score")
    def validate_confidence_score(self, key, value):
        """Validate confidence score is between 0 and 1."""
        if not 0 <= value <= 1:
            raise ValueError("Confidence score must be between 0 and 1")
        return value
    
    @validates("sync_error_count")
    def validate_sync_error_count(self, key, value):
        """Validate sync error count is non-negative."""
        if value < 0:
            raise ValueError("Sync error count must be non-negative")
        return value
    
    def __repr__(self):
        return (
            f"<EbayPublishedMapping("
            f"id={self.id}, "
            f"mapping_id={self.mapping_id}, "
            f"ebay_item_id={self.ebay_item_id}, "
            f"target={self.target_marketplace}:{self.target_product_id}, "
            f"status={self.status})>"
        )


__all__ = [
    "Base",
    "EbayInventoryItem",
    "EbayMappingRecommendation",
    "EbayPublishedMapping",
]

