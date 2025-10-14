/**
 * Core type definitions for FlexiNexus eBay Inventory AI
 */

// ============================================================================
// Marketplace Types
// ============================================================================

export type Marketplace = 'ebay' | 'amazon' | 'shopify'

export type MarketplaceInfo = {
  id: Marketplace
  name: string
  color: string
  icon: string
}

// ============================================================================
// Confidence Types
// ============================================================================

export type ConfidenceLevel = 'high' | 'medium' | 'low'

export interface ConfidenceScore {
  score: number
  level: ConfidenceLevel
  reasoning?: string
}

// ============================================================================
// Product Types
// ============================================================================

export interface ProductInput {
  title: string
  description?: string
  price?: number
  category?: string
  brand?: string
  condition?: string
  features?: string[]
  images?: string[]
  metadata?: Record<string, any>
}

export interface CategoryRecommendation {
  marketplace: Marketplace
  category_id: string
  category_name: string
  category_path: string[]
  confidence: number
  reasoning: string
  attributes?: Record<string, any>
}

export interface MarketplaceRecommendation {
  marketplace: Marketplace
  category: CategoryRecommendation
  confidence: number
  estimated_views?: number
  estimated_sales?: number
  competition_level?: 'low' | 'medium' | 'high'
  recommended_price_range?: {
    min: number
    max: number
    optimal: number
  }
}

export interface RecommendationResult {
  product: ProductInput
  recommendations: MarketplaceRecommendation[]
  overall_confidence: number
  processing_time_ms: number
  timestamp: string
  insights?: BusinessInsight[]
  suggested_optimizations?: string[]
}

export interface BusinessInsight {
  type: 'opportunity' | 'warning' | 'tip'
  title: string
  description: string
  impact: 'high' | 'medium' | 'low'
  marketplace?: Marketplace
}

// ============================================================================
// Batch Processing Types
// ============================================================================

export type BatchStatus = 'pending' | 'processing' | 'completed' | 'failed'

export interface BatchConfiguration {
  marketplaces: Marketplace[]
  confidence_threshold?: number
  include_insights?: boolean
  parallel_processing?: boolean
  max_retries?: number
}

export interface BatchItem {
  id: string
  product: ProductInput
  status: BatchStatus
  result?: RecommendationResult
  error?: string
  processing_time_ms?: number
}

export interface BatchJob {
  id: string
  name: string
  status: BatchStatus
  config: BatchConfiguration
  items: BatchItem[]
  total_items: number
  processed_items: number
  successful_items: number
  failed_items: number
  started_at: string
  completed_at?: string
  total_processing_time_ms?: number
  progress_percentage: number
}

export interface BatchStats {
  total_items: number
  processed: number
  successful: number
  failed: number
  avg_confidence: number
  avg_processing_time_ms: number
  marketplace_distribution: Record<Marketplace, number>
  confidence_distribution: {
    high: number
    medium: number
    low: number
  }
}

// ============================================================================
// Dashboard Types
// ============================================================================

export interface DashboardStats {
  total_recommendations: number
  total_products: number
  avg_confidence: number
  total_processing_time_ms: number
  recommendations_today: number
  recommendations_this_week: number
  recommendations_this_month: number
  marketplace_breakdown: Record<Marketplace, number>
  confidence_breakdown: {
    high: number
    medium: number
    low: number
  }
  recent_activity: RecentActivity[]
}

export interface RecentActivity {
  id: string
  type: 'single' | 'batch'
  product_title: string
  marketplaces: Marketplace[]
  confidence: number
  timestamp: string
}

export interface PerformanceMetrics {
  avg_response_time: number
  p50_response_time: number
  p95_response_time: number
  p99_response_time: number
  success_rate: number
  error_rate: number
  requests_per_minute: number
}

// ============================================================================
// API Types
// ============================================================================

export interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: ApiError
  metadata?: {
    timestamp: string
    request_id: string
    processing_time_ms: number
  }
}

export interface ApiError {
  code: string
  message: string
  details?: Record<string, any>
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
  has_next: boolean
  has_prev: boolean
}

// ============================================================================
// Form Types
// ============================================================================

export interface ProductFormData {
  title: string
  description: string
  price: string
  category: string
  brand: string
  condition: 'new' | 'used' | 'refurbished'
  features: string
  marketplaces: Marketplace[]
}

export interface BulkUploadFormData {
  file: File | null
  marketplaces: Marketplace[]
  confidence_threshold: number
  include_insights: boolean
}

// ============================================================================
// Filter & Sort Types
// ============================================================================

export interface FilterOptions {
  marketplaces?: Marketplace[]
  confidence_levels?: ConfidenceLevel[]
  date_range?: {
    start: string
    end: string
  }
  search_query?: string
}

export type SortField =
  | 'confidence'
  | 'timestamp'
  | 'processing_time'
  | 'title'

export type SortOrder = 'asc' | 'desc'

export interface SortOptions {
  field: SortField
  order: SortOrder
}

// ============================================================================
// UI State Types
// ============================================================================

export interface LoadingState {
  isLoading: boolean
  message?: string
  progress?: number
}

export interface ErrorState {
  hasError: boolean
  message?: string
  code?: string
  retry?: () => void
}

export interface ToastNotification {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  title: string
  description?: string
  duration?: number
}

// ============================================================================
// Export Groups
// ============================================================================

export type {
  // Re-export everything for convenience
  Marketplace,
  MarketplaceInfo,
  ConfidenceLevel,
  ConfidenceScore,
  ProductInput,
  CategoryRecommendation,
  MarketplaceRecommendation,
  RecommendationResult,
  BusinessInsight,
  BatchStatus,
  BatchConfiguration,
  BatchItem,
  BatchJob,
  BatchStats,
  DashboardStats,
  RecentActivity,
  PerformanceMetrics,
  ApiResponse,
  ApiError,
  PaginatedResponse,
  ProductFormData,
  BulkUploadFormData,
  FilterOptions,
  SortField,
  SortOrder,
  SortOptions,
  LoadingState,
  ErrorState,
  ToastNotification,
}
