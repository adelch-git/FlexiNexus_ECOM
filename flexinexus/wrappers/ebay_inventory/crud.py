"""
eBay Inventory Mapping - CRUD Operations.

Production-ready CRUD operations for all database models.
Includes pagination, filtering, sorting, and comprehensive error handling.

Architecture: Wrapper → Database Layer
Quality: Production-ready, type-safe, error handling
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import desc, asc, or_, and_
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from .models import (
    EbayInventoryItem,
    EbayMappingRecommendation,
    EbayPublishedMapping,
)

logger = logging.getLogger("app.wrappers.ebay_inventory.crud")

# ============================================================================
# EBAY INVENTORY ITEM CRUD
# ============================================================================

def create_inventory_item(
    db: Session,
    ebay_item_id: str,
    title: str,
    price: float,
    quantity: int,
    **kwargs
) -> EbayInventoryItem:
    """
    Create a new eBay inventory item.
    
    Args:
        db: Database session
        ebay_item_id: eBay item ID (unique)
        title: Product title
        price: Product price
        quantity: Available quantity
        **kwargs: Additional fields (sku, description, category, etc.)
    
    Returns:
        Created EbayInventoryItem instance
        
    Raises:
        IntegrityError: If ebay_item_id already exists
        ValueError: If validation fails
    """
    try:
        item = EbayInventoryItem(
            ebay_item_id=ebay_item_id,
            title=title,
            price=price,
            quantity=quantity,
            **kwargs
        )
        
        db.add(item)
        db.commit()
        db.refresh(item)
        
        logger.info(f"Created inventory item: {ebay_item_id}")
        return item
        
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Inventory item already exists: {ebay_item_id}")
        raise ValueError(f"Inventory item with ID {ebay_item_id} already exists") from e
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create inventory item: {e}")
        raise


def get_inventory_item(
    db: Session,
    item_id: Optional[UUID] = None,
    ebay_item_id: Optional[str] = None
) -> Optional[EbayInventoryItem]:
    """
    Get inventory item by ID or eBay item ID.
    
    Args:
        db: Database session
        item_id: Internal UUID (optional)
        ebay_item_id: eBay item ID (optional)
    
    Returns:
        EbayInventoryItem instance or None if not found
    """
    try:
        query = db.query(EbayInventoryItem)
        
        if item_id:
            return query.filter(EbayInventoryItem.id == item_id).first()
        elif ebay_item_id:
            return query.filter(EbayInventoryItem.ebay_item_id == ebay_item_id).first()
        else:
            raise ValueError("Either item_id or ebay_item_id must be provided")
            
    except Exception as e:
        logger.error(f"Failed to get inventory item: {e}")
        raise


def get_inventory_items(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    brand: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> List[EbayInventoryItem]:
    """
    Get inventory items with filtering, pagination, and sorting.
    
    Args:
        db: Database session
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        status: Filter by status (ACTIVE, INACTIVE, etc.)
        brand: Filter by brand
        category: Filter by category
        search: Search in title and description
        sort_by: Field to sort by
        sort_order: Sort order (asc or desc)
    
    Returns:
        List of EbayInventoryItem instances
    """
    try:
        query = db.query(EbayInventoryItem)
        
        # Apply filters
        if status:
            query = query.filter(EbayInventoryItem.status == status)
        
        if brand:
            query = query.filter(EbayInventoryItem.brand == brand)
        
        if category:
            query = query.filter(EbayInventoryItem.category == category)
        
        if search:
            search_filter = or_(
                EbayInventoryItem.title.ilike(f"%{search}%"),
                EbayInventoryItem.description.ilike(f"%{search}%"),
                EbayInventoryItem.sku.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        # Apply sorting
        sort_column = getattr(EbayInventoryItem, sort_by, EbayInventoryItem.created_at)
        if sort_order.lower() == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))
        
        # Apply pagination
        items = query.offset(skip).limit(limit).all()
        
        logger.debug(f"Retrieved {len(items)} inventory items")
        return items
        
    except Exception as e:
        logger.error(f"Failed to get inventory items: {e}")
        raise


def update_inventory_item(
    db: Session,
    item_id: UUID,
    **kwargs
) -> Optional[EbayInventoryItem]:
    """
    Update inventory item.
    
    Args:
        db: Database session
        item_id: Item UUID
        **kwargs: Fields to update
    
    Returns:
        Updated EbayInventoryItem instance or None if not found
    """
    try:
        item = db.query(EbayInventoryItem).filter(EbayInventoryItem.id == item_id).first()
        
        if not item:
            logger.warning(f"Inventory item not found: {item_id}")
            return None
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(item, key):
                setattr(item, key, value)
        
        item.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(item)
        
        logger.info(f"Updated inventory item: {item_id}")
        return item
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update inventory item: {e}")
        raise


def delete_inventory_item(
    db: Session,
    item_id: UUID
) -> bool:
    """
    Delete inventory item.
    
    Args:
        db: Database session
        item_id: Item UUID
    
    Returns:
        True if deleted, False if not found
    """
    try:
        item = db.query(EbayInventoryItem).filter(EbayInventoryItem.id == item_id).first()
        
        if not item:
            logger.warning(f"Inventory item not found: {item_id}")
            return False
        
        db.delete(item)
        db.commit()
        
        logger.info(f"Deleted inventory item: {item_id}")
        return True
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete inventory item: {e}")
        raise


def count_inventory_items(
    db: Session,
    status: Optional[str] = None
) -> int:
    """
    Count inventory items.
    
    Args:
        db: Database session
        status: Filter by status (optional)
    
    Returns:
        Total count of items
    """
    try:
        query = db.query(EbayInventoryItem)
        
        if status:
            query = query.filter(EbayInventoryItem.status == status)
        
        count = query.count()
        logger.debug(f"Inventory items count: {count}")
        return count
        
    except Exception as e:
        logger.error(f"Failed to count inventory items: {e}")
        raise


# ============================================================================
# EBAY MAPPING RECOMMENDATION CRUD
# ============================================================================

def create_recommendation(
    db: Session,
    ebay_item_id: str,
    target_marketplace: str,
    target_product_id: str,
    confidence_score: float,
    **kwargs
) -> EbayMappingRecommendation:
    """
    Create a new mapping recommendation.
    
    Args:
        db: Database session
        ebay_item_id: eBay item ID
        target_marketplace: Target marketplace (AMAZON, SHOPIFY, etc.)
        target_product_id: Target product ID
        confidence_score: Confidence score (0-1)
        **kwargs: Additional fields
    
    Returns:
        Created EbayMappingRecommendation instance
    """
    try:
        recommendation = EbayMappingRecommendation(
            ebay_item_id=ebay_item_id,
            target_marketplace=target_marketplace,
            target_product_id=target_product_id,
            confidence_score=confidence_score,
            **kwargs
        )
        
        db.add(recommendation)
        db.commit()
        db.refresh(recommendation)
        
        logger.info(
            f"Created recommendation: {ebay_item_id} -> "
            f"{target_marketplace}:{target_product_id} "
            f"(confidence={confidence_score:.2f})"
        )
        return recommendation
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create recommendation: {e}")
        raise


def get_recommendations(
    db: Session,
    ebay_item_id: Optional[str] = None,
    target_marketplace: Optional[str] = None,
    min_confidence: float = 0.0,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    sort_by: str = "confidence_score",
    sort_order: str = "desc"
) -> List[EbayMappingRecommendation]:
    """
    Get mapping recommendations with filtering and pagination.

    Args:
        db: Database session
        ebay_item_id: Filter by eBay item ID
        target_marketplace: Filter by target marketplace
        min_confidence: Minimum confidence score
        status: Filter by status
        skip: Number of records to skip
        limit: Maximum number of records
        sort_by: Field to sort by
        sort_order: Sort order (asc or desc)

    Returns:
        List of EbayMappingRecommendation instances
    """
    try:
        query = db.query(EbayMappingRecommendation)

        # Apply filters
        if ebay_item_id:
            query = query.filter(EbayMappingRecommendation.ebay_item_id == ebay_item_id)

        if target_marketplace:
            query = query.filter(EbayMappingRecommendation.target_marketplace == target_marketplace)

        if min_confidence > 0:
            query = query.filter(EbayMappingRecommendation.confidence_score >= min_confidence)

        if status:
            query = query.filter(EbayMappingRecommendation.status == status)

        # Apply sorting
        sort_column = getattr(EbayMappingRecommendation, sort_by, EbayMappingRecommendation.confidence_score)
        if sort_order.lower() == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Apply pagination
        recommendations = query.offset(skip).limit(limit).all()

        logger.debug(f"Retrieved {len(recommendations)} recommendations")
        return recommendations

    except Exception as e:
        logger.error(f"Failed to get recommendations: {e}")
        raise


def update_recommendation(
    db: Session,
    recommendation_id: UUID,
    **kwargs
) -> Optional[EbayMappingRecommendation]:
    """
    Update mapping recommendation.

    Args:
        db: Database session
        recommendation_id: Recommendation UUID
        **kwargs: Fields to update

    Returns:
        Updated EbayMappingRecommendation instance or None if not found
    """
    try:
        recommendation = db.query(EbayMappingRecommendation).filter(
            EbayMappingRecommendation.id == recommendation_id
        ).first()

        if not recommendation:
            logger.warning(f"Recommendation not found: {recommendation_id}")
            return None

        # Update fields
        for key, value in kwargs.items():
            if hasattr(recommendation, key):
                setattr(recommendation, key, value)

        recommendation.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(recommendation)

        logger.info(f"Updated recommendation: {recommendation_id}")
        return recommendation

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update recommendation: {e}")
        raise


# ============================================================================
# EBAY PUBLISHED MAPPING CRUD
# ============================================================================

def create_published_mapping(
    db: Session,
    mapping_id: str,
    ebay_item_id: str,
    target_marketplace: str,
    target_product_id: str,
    confidence_score: float,
    **kwargs
) -> EbayPublishedMapping:
    """
    Create a new published mapping.

    Args:
        db: Database session
        mapping_id: Unique mapping identifier
        ebay_item_id: eBay item ID
        target_marketplace: Target marketplace
        target_product_id: Target product ID
        confidence_score: Confidence score (0-1)
        **kwargs: Additional fields

    Returns:
        Created EbayPublishedMapping instance
    """
    try:
        mapping = EbayPublishedMapping(
            mapping_id=mapping_id,
            ebay_item_id=ebay_item_id,
            target_marketplace=target_marketplace,
            target_product_id=target_product_id,
            confidence_score=confidence_score,
            **kwargs
        )

        db.add(mapping)
        db.commit()
        db.refresh(mapping)

        logger.info(
            f"Created published mapping: {mapping_id} "
            f"({ebay_item_id} -> {target_marketplace}:{target_product_id})"
        )
        return mapping

    except IntegrityError as e:
        db.rollback()
        logger.error(f"Mapping already exists: {mapping_id}")
        raise ValueError(f"Mapping with ID {mapping_id} already exists") from e
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create published mapping: {e}")
        raise


def get_published_mapping(
    db: Session,
    mapping_id: Optional[str] = None,
    ebay_item_id: Optional[str] = None,
    target_marketplace: Optional[str] = None
) -> Optional[EbayPublishedMapping]:
    """
    Get published mapping by ID or eBay item ID + marketplace.

    Args:
        db: Database session
        mapping_id: Mapping ID (optional)
        ebay_item_id: eBay item ID (optional)
        target_marketplace: Target marketplace (optional, required if ebay_item_id provided)

    Returns:
        EbayPublishedMapping instance or None if not found
    """
    try:
        query = db.query(EbayPublishedMapping)

        if mapping_id:
            return query.filter(EbayPublishedMapping.mapping_id == mapping_id).first()
        elif ebay_item_id and target_marketplace:
            return query.filter(
                and_(
                    EbayPublishedMapping.ebay_item_id == ebay_item_id,
                    EbayPublishedMapping.target_marketplace == target_marketplace
                )
            ).first()
        else:
            raise ValueError("Either mapping_id or (ebay_item_id + target_marketplace) must be provided")

    except Exception as e:
        logger.error(f"Failed to get published mapping: {e}")
        raise


def get_published_mappings(
    db: Session,
    ebay_item_id: Optional[str] = None,
    target_marketplace: Optional[str] = None,
    status: Optional[str] = None,
    sync_status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    sort_by: str = "published_at",
    sort_order: str = "desc"
) -> List[EbayPublishedMapping]:
    """
    Get published mappings with filtering and pagination.

    Args:
        db: Database session
        ebay_item_id: Filter by eBay item ID
        target_marketplace: Filter by target marketplace
        status: Filter by status
        sync_status: Filter by sync status
        skip: Number of records to skip
        limit: Maximum number of records
        sort_by: Field to sort by
        sort_order: Sort order (asc or desc)

    Returns:
        List of EbayPublishedMapping instances
    """
    try:
        query = db.query(EbayPublishedMapping)

        # Apply filters
        if ebay_item_id:
            query = query.filter(EbayPublishedMapping.ebay_item_id == ebay_item_id)

        if target_marketplace:
            query = query.filter(EbayPublishedMapping.target_marketplace == target_marketplace)

        if status:
            query = query.filter(EbayPublishedMapping.status == status)

        if sync_status:
            query = query.filter(EbayPublishedMapping.sync_status == sync_status)

        # Apply sorting
        sort_column = getattr(EbayPublishedMapping, sort_by, EbayPublishedMapping.published_at)
        if sort_order.lower() == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Apply pagination
        mappings = query.offset(skip).limit(limit).all()

        logger.debug(f"Retrieved {len(mappings)} published mappings")
        return mappings

    except Exception as e:
        logger.error(f"Failed to get published mappings: {e}")
        raise


def update_published_mapping(
    db: Session,
    mapping_id: str,
    **kwargs
) -> Optional[EbayPublishedMapping]:
    """
    Update published mapping.

    Args:
        db: Database session
        mapping_id: Mapping ID
        **kwargs: Fields to update

    Returns:
        Updated EbayPublishedMapping instance or None if not found
    """
    try:
        mapping = db.query(EbayPublishedMapping).filter(
            EbayPublishedMapping.mapping_id == mapping_id
        ).first()

        if not mapping:
            logger.warning(f"Published mapping not found: {mapping_id}")
            return None

        # Update fields
        for key, value in kwargs.items():
            if hasattr(mapping, key):
                setattr(mapping, key, value)

        mapping.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(mapping)

        logger.info(f"Updated published mapping: {mapping_id}")
        return mapping

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update published mapping: {e}")
        raise


__all__ = [
    # Inventory Item CRUD
    "create_inventory_item",
    "get_inventory_item",
    "get_inventory_items",
    "update_inventory_item",
    "delete_inventory_item",
    "count_inventory_items",
    # Recommendation CRUD
    "create_recommendation",
    "get_recommendations",
    "update_recommendation",
    # Published Mapping CRUD
    "create_published_mapping",
    "get_published_mapping",
    "get_published_mappings",
    "update_published_mapping",
]

