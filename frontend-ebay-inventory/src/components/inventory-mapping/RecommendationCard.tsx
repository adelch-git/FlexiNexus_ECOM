/**
 * Recommendation Card Component
 *
 * Displays a single mapping recommendation with confidence score,
 * match reasons, and action buttons.
 */

'use client'

import React from 'react'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import {
  type MappingRecommendation,
  getConfidenceLevel,
  getConfidenceColor,
  MARKETPLACE_INFO,
  type TargetMarketplace,
} from '@/types/inventory-mapping'
import { getProductUrl } from '@/lib/inventory-mapping-api'

interface RecommendationCardProps {
  recommendation: MappingRecommendation
  onPreview: (recommendation: MappingRecommendation) => void
  onPublish?: (recommendation: MappingRecommendation) => void
  isSelected?: boolean
  isLoading?: boolean
}

export default function RecommendationCard({
  recommendation,
  onPreview,
  onPublish,
  isSelected = false,
  isLoading = false,
}: RecommendationCardProps) {
  const confidenceLevel = getConfidenceLevel(recommendation.confidence_score)
  const confidenceColor = getConfidenceColor(confidenceLevel)
  const confidencePercentage = Math.round(recommendation.confidence_score * 100)

  const marketplaceInfo =
    MARKETPLACE_INFO[recommendation.target_marketplace as TargetMarketplace]

  const productUrl = getProductUrl(
    recommendation.target_marketplace,
    recommendation.target_product_id
  )

  return (
    <Card
      className={`transition-all duration-200 hover:shadow-lg ${
        isSelected ? 'ring-2 ring-blue-500' : ''
      }`}
    >
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-lg font-semibold line-clamp-2">
              {recommendation.product_title}
            </CardTitle>
            <CardDescription className="mt-1">
              {marketplaceInfo?.icon} {marketplaceInfo?.name || recommendation.target_marketplace}
            </CardDescription>
          </div>
          <Badge className={confidenceColor}>{confidenceLevel.toUpperCase()}</Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Confidence Score */}
        <div>
          <div className="flex justify-between items-center mb-2">
            <span className="text-sm font-medium">Confidence Score</span>
            <span className="text-sm font-bold">{confidencePercentage}%</span>
          </div>
          <Progress value={confidencePercentage} className="h-2" />
        </div>

        {/* Product ID */}
        <div>
          <span className="text-sm text-gray-500">Product ID: </span>
          <a
            href={productUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-blue-600 hover:underline font-mono"
          >
            {recommendation.target_product_id}
          </a>
        </div>

        {/* Price Estimate */}
        {recommendation.price_estimate && (
          <div>
            <span className="text-sm text-gray-500">Estimated Price: </span>
            <span className="text-sm font-semibold">
              {recommendation.currency || '$'}
              {recommendation.price_estimate.toFixed(2)}
            </span>
          </div>
        )}

        {/* Match Reasons */}
        {recommendation.match_reasons && recommendation.match_reasons.length > 0 && (
          <div>
            <p className="text-sm font-medium mb-2">Why this match?</p>
            <ul className="space-y-1">
              {recommendation.match_reasons.slice(0, 3).map((reason, index) => (
                <li key={index} className="text-sm text-gray-600 flex items-start">
                  <span className="mr-2">•</span>
                  <span>{reason}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Availability Status */}
        {recommendation.availability_status && (
          <div>
            <Badge variant="outline" className="text-xs">
              {recommendation.availability_status}
            </Badge>
          </div>
        )}
      </CardContent>

      <CardFooter className="flex gap-2">
        <Button
          variant="outline"
          className="flex-1"
          onClick={() => onPreview(recommendation)}
          disabled={isLoading}
        >
          Preview
        </Button>
        {onPublish && (
          <Button
            variant="default"
            className="flex-1"
            onClick={() => onPublish(recommendation)}
            disabled={isLoading}
          >
            {isLoading ? 'Publishing...' : 'Quick Publish'}
          </Button>
        )}
      </CardFooter>
    </Card>
  )
}
