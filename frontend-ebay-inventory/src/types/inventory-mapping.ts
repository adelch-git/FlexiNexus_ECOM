/**
 * Type definitions for eBay Inventory Mapping API
 *
 * These types match the backend Pydantic models in:
 * wrappers/ebay_inventory/graphql_client.py
 * wrappers/ebay_inventory/inventory_mapping_router.py
 */

// ============================================================================
// Core Types (match backend Pydantic models)
// ============================================================================

/**
 * Product identifier across marketplaces
 */
export interface ProductIdentifier {
  marketplace: string
  product_id: string
  sku?: string
  upc?: string
  ean?: string
  isbn?: string
}

/**
 * Mapping recommendation from eBay GraphQL API
 */
export interface MappingRecommendation {
  target_product_id: string
  target_marketplace: string
  product_title: string
  product_description?: string
  confidence_score: number
  match_reasons: string[]
  price_estimate?: number
  currency?: string
  availability_status?: string
  product_identifiers?: ProductIdentifier
}

/**
 * Mapping preview before publishing
 */
export interface MappingPreview {
  ebay_item_id: string
  target_marketplace: string
  target_product_id: string
  ebay_item_title?: string
  target_product_title?: string
  warnings: string[]
  key_differences?: Record<string, any>
  estimated_performance?: {
    views_per_day?: number
    conversion_rate?: number
    revenue_potential?: number
  }
}

/**
 * Publish result after mapping creation
 */
export interface PublishResult {
  mapping_id: string
  status: string
  ebay_item_id: string
  target_marketplace: string
  target_product_id: string
  sync_enabled: boolean
  published_at?: string
  errors: string[]
}

// ============================================================================
// API Request Types (match FastAPI endpoints)
// ============================================================================

/**
 * Request for getting mapping recommendations
 */
export interface RecommendRequest {
  ebay_item_id: string
  target_marketplace?: string
  limit?: number
  min_confidence?: number
}

/**
 * Response from recommendations endpoint
 */
export interface RecommendResponse {
  success: boolean
  recommendations: MappingRecommendation[]
  total_count: number
  query_time_ms: number
  meta: {
    ebay_item_id: string
    target_marketplace: string
    environment: string
  }
}

/**
 * Request for previewing a mapping
 */
export interface PreviewRequest {
  ebay_item_id: string
  target_marketplace: string
  target_product_id: string
}

/**
 * Response from preview endpoint
 */
export interface PreviewResponse {
  success: boolean
  preview: MappingPreview
  warnings_count: number
  ready_to_publish: boolean
}

/**
 * Request for publishing a mapping
 */
export interface PublishRequest {
  ebay_item_id: string
  target_marketplace: string
  target_product_id: string
  sync_enabled?: boolean
  confirm: boolean
}

/**
 * Response from publish endpoint
 */
export interface PublishResponse {
  success: boolean
  result: PublishResult
  message: string
}

// ============================================================================
// Health Check Types
// ============================================================================

export interface HealthCheckResponse {
  status: 'healthy' | 'unhealthy' | 'degraded'
  service: string
  environment?: string
  authenticated?: boolean
  graphql_endpoint?: string
  error?: string
}

// ============================================================================
// UI State Types
// ============================================================================

/**
 * Marketplace options
 */
export type TargetMarketplace = 'AMAZON' | 'SHOPIFY' | 'WALMART' | 'EBAY_UK' | 'EBAY_DE'

export const MARKETPLACE_INFO: Record<
  TargetMarketplace,
  { name: string; color: string; icon: string }
> = {
  AMAZON: {
    name: 'Amazon',
    color: 'bg-orange-500',
    icon: '🛍️',
  },
  SHOPIFY: {
    name: 'Shopify',
    color: 'bg-green-500',
    icon: '🏪',
  },
  WALMART: {
    name: 'Walmart',
    color: 'bg-blue-500',
    icon: '🏬',
  },
  EBAY_UK: {
    name: 'eBay UK',
    color: 'bg-purple-500',
    icon: '🇬🇧',
  },
  EBAY_DE: {
    name: 'eBay Germany',
    color: 'bg-red-500',
    icon: '🇩🇪',
  },
}

/**
 * Workflow step for UI
 */
export type WorkflowStep = 'input' | 'recommendations' | 'preview' | 'publish' | 'complete'

/**
 * Workflow state
 */
export interface WorkflowState {
  currentStep: WorkflowStep
  ebayItemId?: string
  selectedMarketplace?: TargetMarketplace
  selectedRecommendation?: MappingRecommendation
  previewData?: MappingPreview
  publishResult?: PublishResult
}

/**
 * Confidence level helper
 */
export type ConfidenceLevel = 'high' | 'medium' | 'low'

export function getConfidenceLevel(score: number): ConfidenceLevel {
  if (score >= 0.8) return 'high'
  if (score >= 0.6) return 'medium'
  return 'low'
}

export function getConfidenceColor(level: ConfidenceLevel): string {
  switch (level) {
    case 'high':
      return 'text-green-600 bg-green-50'
    case 'medium':
      return 'text-yellow-600 bg-yellow-50'
    case 'low':
      return 'text-red-600 bg-red-50'
  }
}

// ============================================================================
// Error Types
// ============================================================================

export interface InventoryMappingError {
  code: string
  message: string
  details?: Record<string, any>
  endpoint?: string
}

// All types are already exported via `export interface` and `export type` above
