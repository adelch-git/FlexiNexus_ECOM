/**
 * Recommendations List Component
 *
 * Displays a grid of mapping recommendations with filtering and sorting.
 */

'use client'

import React, { useState } from 'react'
import RecommendationCard from './RecommendationCard'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  type MappingRecommendation,
  type TargetMarketplace,
  MARKETPLACE_INFO,
} from '@/types/inventory-mapping'

interface RecommendationsListProps {
  recommendations: MappingRecommendation[]
  onPreview: (recommendation: MappingRecommendation) => void
  onPublish?: (recommendation: MappingRecommendation) => void
  isLoading?: boolean
  queryTimeMs?: number
}

export default function RecommendationsList({
  recommendations,
  onPreview,
  onPublish,
  isLoading = false,
  queryTimeMs,
}: RecommendationsListProps) {
  const [selectedMarketplace, setSelectedMarketplace] = useState<string>('all')

  // Group recommendations by marketplace
  const marketplaces = Array.from(
    new Set(recommendations.map((r) => r.target_marketplace))
  )

  // Filter recommendations by selected marketplace
  const filteredRecommendations =
    selectedMarketplace === 'all'
      ? recommendations
      : recommendations.filter((r) => r.target_marketplace === selectedMarketplace)

  // Sort by confidence score (highest first)
  const sortedRecommendations = [...filteredRecommendations].sort(
    (a, b) => b.confidence_score - a.confidence_score
  )

  // Calculate stats
  const highConfidenceCount = recommendations.filter(
    (r) => r.confidence_score >= 0.8
  ).length
  const mediumConfidenceCount = recommendations.filter(
    (r) => r.confidence_score >= 0.6 && r.confidence_score < 0.8
  ).length
  const lowConfidenceCount = recommendations.filter(
    (r) => r.confidence_score < 0.6
  ).length

  if (recommendations.length === 0) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <div className="text-gray-400 text-6xl mb-4">🔍</div>
          <h3 className="text-lg font-semibold mb-2">No Recommendations Found</h3>
          <p className="text-sm text-gray-500">
            Try adjusting your search criteria or check if the eBay item ID is valid.
          </p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Stats Header */}
      <Card>
        <CardContent className="py-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h3 className="text-lg font-semibold">
                {recommendations.length} Recommendation{recommendations.length !== 1 ? 's' : ''} Found
              </h3>
              {queryTimeMs && (
                <p className="text-sm text-gray-500">
                  Query completed in {queryTimeMs.toFixed(0)}ms
                </p>
              )}
            </div>

            <div className="flex gap-2">
              <Badge variant="outline" className="bg-green-50 text-green-700">
                {highConfidenceCount} High
              </Badge>
              <Badge variant="outline" className="bg-yellow-50 text-yellow-700">
                {mediumConfidenceCount} Medium
              </Badge>
              <Badge variant="outline" className="bg-red-50 text-red-700">
                {lowConfidenceCount} Low
              </Badge>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Marketplace Filter Tabs */}
      {marketplaces.length > 1 && (
        <Tabs value={selectedMarketplace} onValueChange={setSelectedMarketplace}>
          <TabsList className="w-full justify-start">
            <TabsTrigger value="all">
              All ({recommendations.length})
            </TabsTrigger>
            {marketplaces.map((marketplace) => {
              const count = recommendations.filter(
                (r) => r.target_marketplace === marketplace
              ).length
              const info = MARKETPLACE_INFO[marketplace as TargetMarketplace]
              return (
                <TabsTrigger key={marketplace} value={marketplace}>
                  {info?.icon} {info?.name || marketplace} ({count})
                </TabsTrigger>
              )
            })}
          </TabsList>
        </Tabs>
      )}

      {/* Recommendations Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sortedRecommendations.map((recommendation, index) => (
          <RecommendationCard
            key={`${recommendation.target_marketplace}-${recommendation.target_product_id}-${index}`}
            recommendation={recommendation}
            onPreview={onPreview}
            onPublish={onPublish}
            isLoading={isLoading}
          />
        ))}
      </div>

      {/* Empty State for Filtered Results */}
      {sortedRecommendations.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500">
              No recommendations found for {selectedMarketplace}
            </p>
            <Button
              variant="outline"
              className="mt-4"
              onClick={() => setSelectedMarketplace('all')}
            >
              Show All Marketplaces
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
