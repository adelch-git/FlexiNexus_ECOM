// Core Types for Gift Genie Ultra Premium v2.0

export interface Product {
  id: string;
  asin?: string;
  title: string;
  price?: number;
  compare_at_price?: number;
  currency?: string;
  image?: string;
  url?: string;
  rating?: number;
  reviews_count?: number;
  categories?: string[];
  brand?: string;
  description?: string;
  features?: string[];
  availability?: string;
  prime_eligible?: boolean;
}

export interface Recommendation {
  product: Product;
  reason: string;
  score: number;
  bullets?: string[];
  badges?: string[];
  confidence?: number;
  match_reasons?: string[];
  ai_insights?: string[];
}

export interface UserSlots {
  relation?: string;
  age?: number;
  interests?: string[];
  occasion?: string;
  budget_eur?: number;
  mode?: 'gift' | 'personal';
  constraints?: string[];
  preferences?: string[];
  gender?: string;
  personality_traits?: string[];
}

export interface SearchRequest {
  query: string;
  mode?: 'gift' | 'personal';
  language?: string;
  page_size?: number;
  platform?: 'ebay' | 'amazon' | 'shopify';
  filters?: SearchFilters;
  user_context?: UserContext;
}

export interface SearchFilters {
  price_min?: number;
  price_max?: number;
  category?: string;
  brand?: string;
  rating_min?: number;
  prime_only?: boolean;
  sort_by?: 'relevance' | 'price_low' | 'price_high' | 'rating' | 'newest';
}

export interface UserContext {
  session_id?: string;
  previous_searches?: string[];
  viewed_products?: string[];
  preferences?: UserPreferences;
  behavior_data?: BehaviorData;
}

export interface UserPreferences {
  favorite_brands?: string[];
  preferred_categories?: string[];
  price_sensitivity?: 'low' | 'medium' | 'high';
  style_preferences?: string[];
  excluded_categories?: string[];
}

export interface BehaviorData {
  search_patterns?: string[];
  click_through_rate?: number;
  average_session_time?: number;
  conversion_rate?: number;
}

export interface SearchResponse {
  items: Recommendation[];
  query_analysis?: QueryAnalysis;
  user_insights?: UserInsights;
  timings_ms?: TimingMetrics;
  suggestions?: SearchSuggestion[];
  total_results?: number;
  total_count?: number;
  page?: number;
  has_more?: boolean;
  gift_notes?: string;
  note?: string;
  ai_summary?: string;
  timings?: TimingMetrics;
  clarification?: string;
}

export interface QueryAnalysis {
  extracted_intentions: UserSlots;
  semantic_concepts: string[];
  sentiment: 'positive' | 'neutral' | 'negative';
  complexity_score: number;
  confidence: number;
  suggested_refinements?: string[];
}

export interface UserInsights {
  persona_match?: string;
  behavioral_insights?: string[];
  recommendation_strategy?: string;
  personalization_applied?: boolean;
}

export interface TimingMetrics {
  llm_ms?: number;
  search_ms?: number;
  total_ms?: number;
  cache_hit?: boolean;
  api_calls?: number;
}

export interface SearchSuggestion {
  query: string;
  reason: string;
  expected_results: number;
}

// UI State Types
export interface UIState {
  isLoading: boolean;
  error?: string;
  search_history: SearchHistoryItem[];
  current_search?: SearchRequest;
  results?: SearchResponse;
  ui_preferences: UIPreferences;
  tutorial_completed: boolean;
  premium_features_unlocked: boolean;
}

export interface SearchHistoryItem {
  id: string;
  query: string;
  timestamp: Date;
  results_count: number;
  user_satisfaction?: number;
}

export interface UIPreferences {
  theme: 'light' | 'dark' | 'auto';
  language: 'fr' | 'en';
  animation_speed: 'slow' | 'normal' | 'fast';
  sound_enabled: boolean;
  notifications_enabled: boolean;
  compact_mode: boolean;
  ai_explanations_enabled: boolean;
}

// API Types
export interface APIResponse<T> {
  data: T;
  success: boolean;
  message?: string;
  error?: string;
  timestamp: string;
}

export interface PlatformStatus {
  platform: string;
  status: 'healthy' | 'degraded' | 'down';
  response_time?: number;
  last_check: Date;
  features_available: string[];
}

// Advanced Features Types
export interface VoiceSearchConfig {
  enabled: boolean;
  language: string;
  continuous: boolean;
  interim_results: boolean;
}

export interface AIInsight {
  type: 'recommendation' | 'trend' | 'personalization' | 'optimization';
  message: string;
  confidence: number;
  actionable: boolean;
  data?: any;
}

export interface RealtimeUpdate {
  type: 'price_change' | 'availability' | 'new_recommendation' | 'trend_alert';
  product_id?: string;
  message: string;
  timestamp: Date;
  priority: 'low' | 'medium' | 'high';
}

// Error Types
export interface AppError {
  code: string;
  message: string;
  details?: string;
  recoverable: boolean;
  timestamp: Date;
}

// Event Types for Analytics
export interface AnalyticsEvent {
  event_type: string;
  user_id?: string;
  session_id: string;
  timestamp: Date;
  properties: Record<string, any>;
}

export interface UserFeedback {
  search_id: string;
  rating: number;
  comment?: string;
  helpful_features?: string[];
  suggestions?: string[];
  timestamp: Date;
}

