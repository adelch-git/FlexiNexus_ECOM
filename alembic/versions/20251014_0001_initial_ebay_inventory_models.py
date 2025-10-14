"""
Initial tables for eBay Inventory Mapping Wrapper.

Revision ID: 20251014_0001
Revises: 
Create Date: 2025-10-14
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251014_0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ebay_inventory_items
    op.create_table(
        'ebay_inventory_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('ebay_item_id', sa.String(length=255), nullable=False),
        sa.Column('sku', sa.String(length=255), nullable=True),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('price', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='USD'),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('condition', sa.String(length=50), nullable=False, server_default='NEW'),
        sa.Column('category', sa.String(length=255), nullable=True),
        sa.Column('category_id', sa.String(length=100), nullable=True),
        sa.Column('brand', sa.String(length=255), nullable=True),
        sa.Column('image_url', sa.Text(), nullable=True),
        sa.Column('image_urls', sa.JSON(), nullable=True),
        sa.Column('upc', sa.String(length=50), nullable=True),
        sa.Column('ean', sa.String(length=50), nullable=True),
        sa.Column('isbn', sa.String(length=50), nullable=True),
        sa.Column('mpn', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='ACTIVE'),
        sa.Column('last_synced', sa.DateTime(), nullable=True),
        sa.Column('sync_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('item_metadata', sa.JSON(), nullable=True),
        sa.Column('item_specifics', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.CheckConstraint("price >= 0", name="check_price_positive"),
        sa.CheckConstraint("quantity >= 0", name="check_quantity_positive"),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE', 'DRAFT', 'ARCHIVED')", name="check_status_valid"),
        sa.CheckConstraint("condition IN ('NEW', 'USED', 'REFURBISHED', 'FOR_PARTS')", name="check_condition_valid"),
    )
    op.create_index('ix_ebay_inventory_items_ebay_item_id', 'ebay_inventory_items', ['ebay_item_id'], unique=True)
    op.create_index('ix_ebay_inventory_items_sku', 'ebay_inventory_items', ['sku'], unique=False)
    op.create_index('idx_ebay_items_status_created', 'ebay_inventory_items', ['status', 'created_at'], unique=False)
    op.create_index('idx_ebay_items_brand_category', 'ebay_inventory_items', ['brand', 'category'], unique=False)
    op.create_index('idx_ebay_items_last_synced', 'ebay_inventory_items', ['last_synced'], unique=False)

    # ebay_mapping_recommendations
    op.create_table(
        'ebay_mapping_recommendations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('ebay_item_id', sa.String(length=255), nullable=False),
        sa.Column('target_marketplace', sa.String(length=50), nullable=False),
        sa.Column('target_product_id', sa.String(length=255), nullable=False),
        sa.Column('target_product_title', sa.Text(), nullable=True),
        sa.Column('target_product_description', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=False),
        sa.Column('match_score', sa.Float(), nullable=True),
        sa.Column('price_similarity_score', sa.Float(), nullable=True),
        sa.Column('title_similarity_score', sa.Float(), nullable=True),
        sa.Column('category_similarity_score', sa.Float(), nullable=True),
        sa.Column('match_reasons', sa.JSON(), nullable=True),
        sa.Column('warnings', sa.JSON(), nullable=True),
        sa.Column('price_estimate', sa.Float(), nullable=True),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='USD'),
        sa.Column('price_difference_percent', sa.Float(), nullable=True),
        sa.Column('availability_status', sa.String(length=50), nullable=True),
        sa.Column('product_identifiers', sa.JSON(), nullable=True),
        sa.Column('recommendation_type', sa.String(length=50), nullable=False, server_default='AI_GENERATED'),
        sa.Column('algorithm_version', sa.String(length=50), nullable=True),
        sa.Column('consensus_weights', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', sa.String(length=255), nullable=True),
        sa.Column('recommendation_metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.CheckConstraint("confidence_score >= 0 AND confidence_score <= 1", name="check_confidence_score_range"),
        sa.CheckConstraint("status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'PUBLISHED')", name="check_recommendation_status_valid"),
    )
    op.create_index('ix_ebay_mapping_recommendations_ebay_item_id', 'ebay_mapping_recommendations', ['ebay_item_id'], unique=False)
    op.create_index('ix_ebay_mapping_recommendations_target_marketplace', 'ebay_mapping_recommendations', ['target_marketplace'], unique=False)
    op.create_index('idx_recommendations_item_marketplace', 'ebay_mapping_recommendations', ['ebay_item_id', 'target_marketplace'], unique=False)
    op.create_index('idx_recommendations_confidence', 'ebay_mapping_recommendations', ['confidence_score'], unique=False)
    op.create_index('idx_recommendations_status_created', 'ebay_mapping_recommendations', ['status', 'created_at'], unique=False)

    # ebay_published_mappings
    op.create_table(
        'ebay_published_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('mapping_id', sa.String(length=255), nullable=False),
        sa.Column('ebay_item_id', sa.String(length=255), nullable=False),
        sa.Column('target_marketplace', sa.String(length=50), nullable=False),
        sa.Column('target_product_id', sa.String(length=255), nullable=False),
        sa.Column('confidence_score', sa.Float(), nullable=False),
        sa.Column('mapping_type', sa.String(length=50), nullable=False, server_default='MANUAL'),
        sa.Column('sync_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('sync_frequency', sa.String(length=50), nullable=False, server_default='HOURLY'),
        sa.Column('last_sync_at', sa.DateTime(), nullable=True),
        sa.Column('next_sync_at', sa.DateTime(), nullable=True),
        sa.Column('sync_status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('sync_error_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_sync_error', sa.Text(), nullable=True),
        sa.Column('published_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('published_by', sa.String(length=255), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='ACTIVE'),
        sa.Column('deactivated_at', sa.DateTime(), nullable=True),
        sa.Column('deactivated_by', sa.String(length=255), nullable=True),
        sa.Column('deactivation_reason', sa.Text(), nullable=True),
        sa.Column('total_syncs', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('successful_syncs', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed_syncs', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('avg_sync_time_ms', sa.Float(), nullable=True),
        sa.Column('mapping_metadata', sa.JSON(), nullable=True),
        sa.Column('sync_history', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.CheckConstraint("confidence_score >= 0 AND confidence_score <= 1", name="check_mapping_confidence_range"),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE', 'PAUSED', 'ERROR')", name="check_mapping_status_valid"),
        sa.CheckConstraint("sync_status IN ('PENDING', 'SYNCING', 'SUCCESS', 'FAILED')", name="check_sync_status_valid"),
        sa.CheckConstraint("sync_error_count >= 0", name="check_sync_error_count_positive"),
    )
    op.create_index('ix_ebay_published_mappings_mapping_id', 'ebay_published_mappings', ['mapping_id'], unique=True)
    op.create_index('ix_ebay_published_mappings_ebay_item_id', 'ebay_published_mappings', ['ebay_item_id'], unique=False)
    op.create_index('ix_ebay_published_mappings_target_marketplace', 'ebay_published_mappings', ['target_marketplace'], unique=False)
    op.create_index('idx_mappings_item_marketplace', 'ebay_published_mappings', ['ebay_item_id', 'target_marketplace'], unique=False)
    op.create_index('idx_mappings_status_sync', 'ebay_published_mappings', ['status', 'sync_status'], unique=False)
    op.create_index('idx_mappings_next_sync', 'ebay_published_mappings', ['next_sync_at'], unique=False)
    op.create_index('idx_mappings_published_at', 'ebay_published_mappings', ['published_at'], unique=False)


def downgrade() -> None:
    # drop in reverse order of creation
    op.drop_index('idx_mappings_published_at', table_name='ebay_published_mappings')
    op.drop_index('idx_mappings_next_sync', table_name='ebay_published_mappings')
    op.drop_index('idx_mappings_status_sync', table_name='ebay_published_mappings')
    op.drop_index('idx_mappings_item_marketplace', table_name='ebay_published_mappings')
    op.drop_index('ix_ebay_published_mappings_target_marketplace', table_name='ebay_published_mappings')
    op.drop_index('ix_ebay_published_mappings_ebay_item_id', table_name='ebay_published_mappings')
    op.drop_index('ix_ebay_published_mappings_mapping_id', table_name='ebay_published_mappings')
    op.drop_table('ebay_published_mappings')

    op.drop_index('idx_recommendations_status_created', table_name='ebay_mapping_recommendations')
    op.drop_index('idx_recommendations_confidence', table_name='ebay_mapping_recommendations')
    op.drop_index('idx_recommendations_item_marketplace', table_name='ebay_mapping_recommendations')
    op.drop_index('ix_ebay_mapping_recommendations_target_marketplace', table_name='ebay_mapping_recommendations')
    op.drop_index('ix_ebay_mapping_recommendations_ebay_item_id', table_name='ebay_mapping_recommendations')
    op.drop_table('ebay_mapping_recommendations')

    op.drop_index('idx_ebay_items_last_synced', table_name='ebay_inventory_items')
    op.drop_index('idx_ebay_items_brand_category', table_name='ebay_inventory_items')
    op.drop_index('idx_ebay_items_status_created', table_name='ebay_inventory_items')
    op.drop_index('ix_ebay_inventory_items_sku', table_name='ebay_inventory_items')
    op.drop_index('ix_ebay_inventory_items_ebay_item_id', table_name='ebay_inventory_items')
    op.drop_table('ebay_inventory_items')

