-- FlexiNexus PostgreSQL Initialization Script
-- Phase 3.3: One-Click Deployment
--
-- Creates database schema for feedback storage and metadata

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =============================================================================
-- FEEDBACK STORAGE TABLES
-- =============================================================================

-- Feedback submissions table
CREATE TABLE IF NOT EXISTS feedback_submissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    mapping_id VARCHAR(255) NOT NULL,
    feedback_type VARCHAR(50) NOT NULL CHECK (feedback_type IN ('correction', 'confirmation', 'suggestion')),
    suggested_concept VARCHAR(255),
    correct_concept VARCHAR(255),
    reason TEXT,
    confidence VARCHAR(20) CHECK (confidence IN ('low', 'medium', 'high')),
    user_id VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index on mapping_id for fast lookups
CREATE INDEX IF NOT EXISTS idx_feedback_mapping_id ON feedback_submissions(mapping_id);

-- Index on feedback_type for analytics
CREATE INDEX IF NOT EXISTS idx_feedback_type ON feedback_submissions(feedback_type);

-- Index on created_at for time-based queries
CREATE INDEX IF NOT EXISTS idx_feedback_created_at ON feedback_submissions(created_at DESC);

-- Index on user_id for user-specific queries
CREATE INDEX IF NOT EXISTS idx_feedback_user_id ON feedback_submissions(user_id);

-- =============================================================================
-- ONTOLOGY METADATA TABLES
-- =============================================================================

-- Ontology versions table
CREATE TABLE IF NOT EXISTS ontology_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    api_name VARCHAR(255) NOT NULL,
    version VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('draft', 'active', 'deprecated')),
    quality_score DECIMAL(5, 3),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (api_name, version)
);

CREATE INDEX IF NOT EXISTS idx_ontology_api_name ON ontology_versions(api_name);
CREATE INDEX IF NOT EXISTS idx_ontology_status ON ontology_versions(status);

-- =============================================================================
-- MAPPING HISTORY TABLES
-- =============================================================================

-- Mapping changes history
CREATE TABLE IF NOT EXISTS mapping_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    api_name VARCHAR(255) NOT NULL,
    field_path VARCHAR(500) NOT NULL,
    old_concept VARCHAR(255),
    new_concept VARCHAR(255) NOT NULL,
    change_reason TEXT,
    confidence_before DECIMAL(5, 3),
    confidence_after DECIMAL(5, 3),
    changed_by VARCHAR(255),
    change_type VARCHAR(50) CHECK (change_type IN ('manual', 'feedback', 'retrain', 'auto')),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mapping_history_api ON mapping_history(api_name);
CREATE INDEX IF NOT EXISTS idx_mapping_history_field ON mapping_history(field_path);
CREATE INDEX IF NOT EXISTS idx_mapping_history_created ON mapping_history(created_at DESC);

-- =============================================================================
-- ANALYTICS TABLES
-- =============================================================================

-- API usage statistics
CREATE TABLE IF NOT EXISTS api_usage_stats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    api_name VARCHAR(255) NOT NULL,
    endpoint VARCHAR(500),
    method VARCHAR(10),
    response_time_ms INTEGER,
    status_code INTEGER,
    error_message TEXT,
    user_id VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_usage_api_name ON api_usage_stats(api_name);
CREATE INDEX IF NOT EXISTS idx_usage_timestamp ON api_usage_stats(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_usage_status ON api_usage_stats(status_code);

-- =============================================================================
-- QUALITY METRICS TABLES
-- =============================================================================

-- Quality metrics snapshots
CREATE TABLE IF NOT EXISTS quality_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    api_name VARCHAR(255) NOT NULL,
    version VARCHAR(50),
    metric_type VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10, 5),
    details JSONB DEFAULT '{}',
    computed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_quality_api ON quality_metrics(api_name);
CREATE INDEX IF NOT EXISTS idx_quality_type ON quality_metrics(metric_type);
CREATE INDEX IF NOT EXISTS idx_quality_computed ON quality_metrics(computed_at DESC);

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

-- Triggers for updated_at
CREATE TRIGGER update_feedback_submissions_updated_at
    BEFORE UPDATE ON feedback_submissions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_ontology_versions_updated_at
    BEFORE UPDATE ON ontology_versions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- INITIAL DATA / SEED DATA
-- =============================================================================

-- Insert default ontology versions for existing APIs
INSERT INTO ontology_versions (api_name, version, status, quality_score, metadata)
VALUES
    ('shopify', '2024-01', 'active', 0.920, '{"source": "manual", "mappings_count": 150}'),
    ('stripe', '2023-10-16', 'active', 0.895, '{"source": "manual", "mappings_count": 120}'),
    ('github', 'v3', 'active', 0.880, '{"source": "auto-generated", "mappings_count": 200}'),
    ('ebay', 'v1', 'active', 0.870, '{"source": "manual", "mappings_count": 180}')
ON CONFLICT (api_name, version) DO NOTHING;

-- Grant permissions (adjust user if needed)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO flexinexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO flexinexus;
GRANT USAGE ON SCHEMA public TO flexinexus;

-- =============================================================================
-- VIEWS FOR COMMON QUERIES
-- =============================================================================

-- View for recent feedback summary
CREATE OR REPLACE VIEW recent_feedback_summary AS
SELECT
    mapping_id,
    feedback_type,
    COUNT(*) as feedback_count,
    AVG(CASE confidence
        WHEN 'high' THEN 1.0
        WHEN 'medium' THEN 0.5
        ELSE 0.2
    END) as avg_confidence_score,
    MAX(created_at) as last_feedback_at
FROM feedback_submissions
WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '30 days'
GROUP BY mapping_id, feedback_type;

-- View for API quality trends
CREATE OR REPLACE VIEW api_quality_trends AS
SELECT
    api_name,
    metric_type,
    AVG(metric_value) as avg_value,
    MAX(metric_value) as max_value,
    MIN(metric_value) as min_value,
    COUNT(*) as measurement_count,
    MAX(computed_at) as latest_measurement
FROM quality_metrics
WHERE computed_at >= CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY api_name, metric_type;

-- =============================================================================
-- COMPLETION
-- =============================================================================

-- Vacuum and analyze for optimal performance
VACUUM ANALYZE;

-- Success message
DO $$
BEGIN
    RAISE NOTICE 'FlexiNexus database initialized successfully!';
    RAISE NOTICE 'Tables created: feedback_submissions, ontology_versions, mapping_history, api_usage_stats, quality_metrics';
    RAISE NOTICE 'Views created: recent_feedback_summary, api_quality_trends';
END $$;
