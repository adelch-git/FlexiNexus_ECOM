/**
 * React Query hooks for API operations
 * Provides type-safe, cached data fetching with automatic refetching
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  getSingleRecommendation,
  createBatchJob,
  getBatchJob,
  listBatchJobs,
  cancelBatchJob,
  getDashboardStats,
  getPerformanceMetrics,
  uploadCSV,
  checkHealth,
} from '@/lib/api'
import type {
  ProductInput,
  RecommendationResult,
  BatchJob,
  BatchConfiguration,
  DashboardStats,
} from '@/types'
import { toast } from 'react-hot-toast'

// ============================================================================
// Query Keys
// ============================================================================

export const queryKeys = {
  health: ['health'] as const,
  recommendation: (product: ProductInput) => ['recommendation', product] as const,
  batchJob: (id: string) => ['batch', id] as const,
  batchJobs: ['batch', 'list'] as const,
  dashboardStats: ['stats', 'dashboard'] as const,
  performanceMetrics: (range: string) => ['stats', 'performance', range] as const,
}

// ============================================================================
// Health Check
// ============================================================================

export function useHealthCheck() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: checkHealth,
    refetchInterval: 30000, // Check every 30 seconds
    retry: 3,
  })
}

// ============================================================================
// Single Product Recommendation
// ============================================================================

export function useRecommendation() {
  return useMutation({
    mutationFn: (product: ProductInput) => getSingleRecommendation(product),
    onSuccess: (data) => {
      toast.success('Recommendations generated successfully!', {
        duration: 3000,
        position: 'top-right',
      })
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to generate recommendations', {
        duration: 5000,
        position: 'top-right',
      })
    },
  })
}

// ============================================================================
// Batch Processing
// ============================================================================

export function useCreateBatch() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      products,
      config,
    }: {
      products: ProductInput[]
      config: BatchConfiguration
    }) => createBatchJob(products, config),
    onSuccess: (data) => {
      // Invalidate batch list to show new job
      queryClient.invalidateQueries({ queryKey: queryKeys.batchJobs })

      toast.success(`Batch job created: ${data.name}`, {
        duration: 3000,
        position: 'top-right',
      })
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to create batch job', {
        duration: 5000,
        position: 'top-right',
      })
    },
  })
}

export function useBatchJob(jobId: string | null, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: queryKeys.batchJob(jobId || ''),
    queryFn: () => getBatchJob(jobId!),
    enabled: !!jobId && options?.enabled !== false,
    refetchInterval: (query) => {
      // Auto-refetch every 2 seconds if job is processing
      const data = query.state.data as BatchJob | undefined
      return data?.status === 'processing' ? 2000 : false
    },
  })
}

export function useBatchJobs(limit: number = 20, offset: number = 0) {
  return useQuery({
    queryKey: [...queryKeys.batchJobs, limit, offset],
    queryFn: () => listBatchJobs(limit, offset),
    staleTime: 30000, // Consider fresh for 30 seconds
  })
}

export function useCancelBatch() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (jobId: string) => cancelBatchJob(jobId),
    onSuccess: (_, jobId) => {
      // Invalidate specific batch job
      queryClient.invalidateQueries({ queryKey: queryKeys.batchJob(jobId) })
      queryClient.invalidateQueries({ queryKey: queryKeys.batchJobs })

      toast.success('Batch job cancelled', {
        duration: 3000,
        position: 'top-right',
      })
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to cancel batch job', {
        duration: 5000,
        position: 'top-right',
      })
    },
  })
}

export function useUploadCSV() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      file,
      config,
    }: {
      file: File
      config: BatchConfiguration
    }) => uploadCSV(file, config),
    onSuccess: (data) => {
      // Invalidate batch list
      queryClient.invalidateQueries({ queryKey: queryKeys.batchJobs })

      toast.success(`CSV uploaded successfully: ${data.total_items} products`, {
        duration: 3000,
        position: 'top-right',
      })
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to upload CSV', {
        duration: 5000,
        position: 'top-right',
      })
    },
  })
}

// ============================================================================
// Dashboard & Analytics
// ============================================================================

export function useDashboardStats() {
  return useQuery({
    queryKey: queryKeys.dashboardStats,
    queryFn: getDashboardStats,
    staleTime: 60000, // Consider fresh for 1 minute
    refetchInterval: 60000, // Refetch every minute
  })
}

export function usePerformanceMetrics(
  timeRange: '1h' | '24h' | '7d' | '30d' = '24h'
) {
  return useQuery({
    queryKey: queryKeys.performanceMetrics(timeRange),
    queryFn: () => getPerformanceMetrics(timeRange),
    staleTime: 30000, // Consider fresh for 30 seconds
  })
}

// ============================================================================
// Optimistic Updates Helper
// ============================================================================

export function useOptimisticUpdate() {
  const queryClient = useQueryClient()

  const updateBatchJobOptimistically = (
    jobId: string,
    updater: (old: BatchJob) => BatchJob
  ) => {
    queryClient.setQueryData<BatchJob>(queryKeys.batchJob(jobId), updater)
  }

  const updateDashboardStatsOptimistically = (
    updater: (old: DashboardStats) => DashboardStats
  ) => {
    queryClient.setQueryData<DashboardStats>(
      queryKeys.dashboardStats,
      updater
    )
  }

  return {
    updateBatchJobOptimistically,
    updateDashboardStatsOptimistically,
  }
}

// ============================================================================
// Prefetch Helpers
// ============================================================================

export function usePrefetch() {
  const queryClient = useQueryClient()

  const prefetchBatchJob = (jobId: string) => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.batchJob(jobId),
      queryFn: () => getBatchJob(jobId),
    })
  }

  const prefetchDashboardStats = () => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.dashboardStats,
      queryFn: getDashboardStats,
    })
  }

  return {
    prefetchBatchJob,
    prefetchDashboardStats,
  }
}
