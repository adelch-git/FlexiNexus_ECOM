-- eBay Inventory Mapping Wrapper - Database Initialization Script
-- FlexiNexus Commercial Product
--
-- Creates database schema for eBay inventory mapping wrapper
-- Production-ready with proper indexes, constraints, and extensions

-- =============================================================================
-- EXTENSIONS
-- =============================================================================

-- UUID support
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Full-text search support
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- JSON support (built-in for PostgreSQL 9.4+)
-- No extension needed

-- =============================================================================
-- EBAY INVENTORY ITEMS TABLE
-- =============================================================================

CREATE TABLE IF NOT EXISTS ebay_inventory_items (
    -- Primary key
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- eBay identifiers
    ebay_item_id VARCHAR(255) UNIQUE NOT NULL,
    sku VARCHAR(255),
    
    -- Product information
    title TEXT NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    condition VARCHAR(50) NOT NULL DEFAULT 'NEW' CHECK (condition IN ('NEW', 'USED', 'REFURBISHED', 'FOR_PARTS')),
    
    -- Categorization
    category VARCHAR(255),
    category_id VARCHAR(100),
    brand VARCHAR(255),
    
    -- Media
    image_url TEXT,
    image_urls JSONB DEFAULT '[]',
    
    -- Product identifiers
    upc VARCHAR(50),
    ean VARCHAR(50),
    isbn VARCHAR(50),
    mpn VARCHAR(100),
    
    -- Status and sync
    status VARCHAR(50) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE', 'DRAFT', 'ARCHIVED')),
    last_synced TIMESTAMP WITH TIME ZONE,
    sync_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    
    -- Flexible metadata storage (item_metadata to avoid SQLAlchemy reserved name)
    item_metadata JSONB DEFAULT '{}',
    item_specifics JSONB DEFAULT '{}',
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for ebay_inventory_items
CREATE INDEX IF NOT EXISTS idx_ebay_items_ebay_item_id ON ebay_inventory_items(ebay_item_id);
CREATE INDEX IF NOT EXISTS idx_ebay_items_sku ON ebay_inventory_items(sku);
CREATE INDEX IF NOT EXISTS idx_ebay_items_status ON ebay_inventory_items(status);
CREATE INDEX IF NOT EXISTS idx_ebay_items_status_created ON ebay_inventory_items(status, created_at);
CREATE INDEX IF NOT EXISTS idx_ebay_items_brand_category ON ebay_inventory_items(brand, category);
CREATE INDEX IF NOT EXISTS idx_ebay_items_last_synced ON ebay_inventory_items(last_synced);

-- Full-text search index on title and description
CREATE INDEX IF NOT EXISTS idx_ebay_items_title_trgm ON ebay_inventory_items USING gin(title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_ebay_items_description_trgm ON ebay_inventory_items USING gin(description gin_trgm_ops);

-- =============================================================================
-- EBAY MAPPING RECOMMENDATIONS TABLE
-- =============================================================================

CREATE TABLE IF NOT EXISTS ebay_mapping_recommendations (
    -- Primary key
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Source item
    ebay_item_id VARCHAR(255) NOT NULL,
    
    -- Target marketplace and product
    target_marketplace VARCHAR(50) NOT NULL,
    target_product_id VARCHAR(255) NOT NULL,
    target_product_title TEXT,
    target_product_description TEXT,
    
    -- Recommendation scoring
    confidence_score DECIMAL(5, 4) NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    match_score DECIMAL(5, 4) CHECK (match_score >= 0 AND match_score <= 1),
    price_similarity_score DECIMAL(5, 4) CHECK (price_similarity_score >= 0 AND price_similarity_score <= 1),
    title_similarity_score DECIMAL(5, 4) CHECK (title_similarity_score >= 0 AND title_similarity_score <= 1),
    category_similarity_score DECIMAL(5, 4) CHECK (category_similarity_score >= 0 AND category_similarity_score <= 1),
    
    -- Match details
    match_reasons JSONB DEFAULT '[]',
    warnings JSONB DEFAULT '[]',
    
    -- Price information
    price_estimate DECIMAL(10, 2),
    currency VARCHAR(10) DEFAULT 'USD',
    price_difference_percent DECIMAL(5, 2),
    
    -- Product details
    availability_status VARCHAR(50),
    product_identifiers JSONB DEFAULT '{}',
    
    -- Recommendation metadata
    recommendation_type VARCHAR(50) NOT NULL DEFAULT 'AI_GENERATED',
    algorithm_version VARCHAR(50),
    consensus_weights JSONB DEFAULT '{}',
    
    -- Status
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'PUBLISHED')),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    reviewed_by VARCHAR(255),
    
    -- Flexible metadata (recommendation_metadata to avoid SQLAlchemy reserved name)
    recommendation_metadata JSONB DEFAULT '{}',

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for ebay_mapping_recommendations
CREATE INDEX IF NOT EXISTS idx_recommendations_ebay_item_id ON ebay_mapping_recommendations(ebay_item_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_target_marketplace ON ebay_mapping_recommendations(target_marketplace);
CREATE INDEX IF NOT EXISTS idx_recommendations_item_marketplace ON ebay_mapping_recommendations(ebay_item_id, target_marketplace);
CREATE INDEX IF NOT EXISTS idx_recommendations_confidence ON ebay_mapping_recommendations(confidence_score);
CREATE INDEX IF NOT EXISTS idx_recommendations_status ON ebay_mapping_recommendations(status);
CREATE INDEX IF NOT EXISTS idx_recommendations_status_created ON ebay_mapping_recommendations(status, created_at);

-- =============================================================================
-- EBAY PUBLISHED MAPPINGS TABLE
-- =============================================================================

CREATE TABLE IF NOT EXISTS ebay_published_mappings (
    -- Primary key
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Mapping identifier
    mapping_id VARCHAR(255) UNIQUE NOT NULL,
    
    -- Source item
    ebay_item_id VARCHAR(255) NOT NULL,
    
    -- Target marketplace and product
    target_marketplace VARCHAR(50) NOT NULL,
    target_product_id VARCHAR(255) NOT NULL,
    
    -- Mapping details
    confidence_score DECIMAL(5, 4) NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    mapping_type VARCHAR(50) NOT NULL DEFAULT 'MANUAL',
    
    -- Sync configuration
    sync_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    sync_frequency VARCHAR(50) DEFAULT 'HOURLY',
    last_sync_at TIMESTAMP WITH TIME ZONE,
    next_sync_at TIMESTAMP WITH TIME ZONE,
    
    -- Sync status
    sync_status VARCHAR(50) NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING', 'SYNCING', 'SUCCESS', 'FAILED')),
    sync_error_count INTEGER NOT NULL DEFAULT 0 CHECK (sync_error_count >= 0),
    last_sync_error TEXT,
    
    -- Publishing details
    published_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    published_by VARCHAR(255),
    
    -- Status
    status VARCHAR(50) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE', 'PAUSED', 'ERROR')),
    deactivated_at TIMESTAMP WITH TIME ZONE,
    deactivated_by VARCHAR(255),
    deactivation_reason TEXT,
    
    -- Performance metrics
    total_syncs INTEGER NOT NULL DEFAULT 0,
    successful_syncs INTEGER NOT NULL DEFAULT 0,
    failed_syncs INTEGER NOT NULL DEFAULT 0,
    avg_sync_time_ms DECIMAL(10, 2),
    
    -- Flexible metadata (mapping_metadata to avoid SQLAlchemy reserved name)
    mapping_metadata JSONB DEFAULT '{}',
    sync_history JSONB DEFAULT '[]',
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for ebay_published_mappings
CREATE INDEX IF NOT EXISTS idx_mappings_mapping_id ON ebay_published_mappings(mapping_id);
CREATE INDEX IF NOT EXISTS idx_mappings_ebay_item_id ON ebay_published_mappings(ebay_item_id);
CREATE INDEX IF NOT EXISTS idx_mappings_target_marketplace ON ebay_published_mappings(target_marketplace);
CREATE INDEX IF NOT EXISTS idx_mappings_item_marketplace ON ebay_published_mappings(ebay_item_id, target_marketplace);
CREATE INDEX IF NOT EXISTS idx_mappings_status ON ebay_published_mappings(status);
CREATE INDEX IF NOT EXISTS idx_mappings_sync_status ON ebay_published_mappings(sync_status);
CREATE INDEX IF NOT EXISTS idx_mappings_status_sync ON ebay_published_mappings(status, sync_status);
CREATE INDEX IF NOT EXISTS idx_mappings_next_sync ON ebay_published_mappings(next_sync_at);
CREATE INDEX IF NOT EXISTS idx_mappings_published_at ON ebay_published_mappings(published_at);

-- =============================================================================
-- TRIGGERS FOR UPDATED_AT
-- =============================================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for ebay_inventory_items
DROP TRIGGER IF EXISTS update_ebay_inventory_items_updated_at ON ebay_inventory_items;
CREATE TRIGGER update_ebay_inventory_items_updated_at
    BEFORE UPDATE ON ebay_inventory_items
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for ebay_mapping_recommendations
DROP TRIGGER IF EXISTS update_ebay_mapping_recommendations_updated_at ON ebay_mapping_recommendations;
CREATE TRIGGER update_ebay_mapping_recommendations_updated_at
    BEFORE UPDATE ON ebay_mapping_recommendations
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for ebay_published_mappings
DROP TRIGGER IF EXISTS update_ebay_published_mappings_updated_at ON ebay_published_mappings;
CREATE TRIGGER update_ebay_published_mappings_updated_at
    BEFORE UPDATE ON ebay_published_mappings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- COMMENTS
-- =============================================================================

COMMENT ON TABLE ebay_inventory_items IS 'eBay inventory items for mapping and synchronization';
COMMENT ON TABLE ebay_mapping_recommendations IS 'AI-generated mapping recommendations for eBay items';
COMMENT ON TABLE ebay_published_mappings IS 'Published inventory mappings between eBay and target marketplaces';

-- =============================================================================
-- COMPLETION MESSAGE
-- =============================================================================

DO $$
BEGIN
    RAISE NOTICE '✅ eBay Inventory Mapping database schema created successfully';
    RAISE NOTICE 'Tables created: ebay_inventory_items, ebay_mapping_recommendations, ebay_published_mappings';
    RAISE NOTICE 'Indexes created: 20+ indexes for optimal query performance';
    RAISE NOTICE 'Triggers created: updated_at triggers for all tables';
END $$;

