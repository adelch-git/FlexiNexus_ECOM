'use client'

import * as React from 'react'
import { motion } from 'framer-motion'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ConfidenceMeter } from '@/components/confidence-meter'
import {
  TrendingUp,
  Eye,
  ShoppingCart,
  AlertTriangle,
  ChevronRight,
} from 'lucide-react'
import { cn, formatNumber, formatPrice } from '@/lib/utils'
import type { MarketplaceRecommendation, Marketplace } from '@/types'

interface MarketplaceCardProps {
  recommendation: MarketplaceRecommendation
  index?: number
  onViewDetails?: () => void
  className?: string
}

const marketplaceConfig = {
  ebay: {
    name: 'eBay',
    color: 'bg-[#e53238]',
    gradient: 'from-[#e53238] to-[#b32027]',
  },
  amazon: {
    name: 'Amazon',
    color: 'bg-[#ff9900]',
    gradient: 'from-[#ff9900] to-[#cc7a00]',
  },
  shopify: {
    name: 'Shopify',
    color: 'bg-[#96bf48]',
    gradient: 'from-[#96bf48] to-[#7a9c3a]',
  },
}

const competitionConfig = {
  low: { label: 'Low Competition', color: 'text-success', icon: TrendingUp },
  medium: { label: 'Medium Competition', color: 'text-warning', icon: AlertTriangle },
  high: { label: 'High Competition', color: 'text-danger', icon: AlertTriangle },
}

/**
 * Premium marketplace recommendation card
 * Displays AI-powered category suggestions with confidence scores and business insights
 */
export function MarketplaceCard({
  recommendation,
  index = 0,
  onViewDetails,
  className,
}: MarketplaceCardProps) {
  const marketplace = recommendation.marketplace
  const config = marketplaceConfig[marketplace]
  const competition = recommendation.competition_level
  const competitionInfo = competition ? competitionConfig[competition] : null
  const CompetitionIcon = competitionInfo?.icon

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.1 }}
    >
      <Card
        className={cn(
          'card-hover overflow-hidden border-2 transition-all hover:border-primary/50',
          className
        )}
      >
        {/* Marketplace header with gradient */}
        <div className={cn('h-2 bg-gradient-to-r', config.gradient)} />

        <CardHeader className="pb-3">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <CardTitle className="flex items-center gap-2 text-lg">
                <span
                  className={cn(
                    'inline-block h-3 w-3 rounded-full',
                    config.color
                  )}
                />
                {config.name}
              </CardTitle>
              <CardDescription className="mt-1">
                {recommendation.category.category_name}
              </CardDescription>
            </div>
            <Badge variant="outline" className="ml-2">
              Rank #{index + 1}
            </Badge>
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* Confidence meter */}
          <ConfidenceMeter
            score={recommendation.confidence}
            size="md"
            animated={true}
          />

          {/* Category path */}
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">
              Category Path
            </p>
            <div className="flex flex-wrap items-center gap-1 text-xs">
              {recommendation.category.category_path.map((path, idx) => (
                <React.Fragment key={idx}>
                  <span className="text-foreground">{path}</span>
                  {idx < recommendation.category.category_path.length - 1 && (
                    <ChevronRight className="h-3 w-3 text-muted-foreground" />
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>

          {/* Business metrics */}
          <div className="grid grid-cols-2 gap-3">
            {recommendation.estimated_views !== undefined && (
              <div className="space-y-1 rounded-lg border bg-muted/30 p-3">
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  <Eye className="h-3 w-3" />
                  <span>Est. Views</span>
                </div>
                <p className="text-lg font-bold">
                  {formatNumber(recommendation.estimated_views)}
                </p>
              </div>
            )}

            {recommendation.estimated_sales !== undefined && (
              <div className="space-y-1 rounded-lg border bg-muted/30 p-3">
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  <ShoppingCart className="h-3 w-3" />
                  <span>Est. Sales</span>
                </div>
                <p className="text-lg font-bold">
                  {formatNumber(recommendation.estimated_sales)}
                </p>
              </div>
            )}
          </div>

          {/* Price range */}
          {recommendation.recommended_price_range && (
            <div className="space-y-2 rounded-lg border bg-muted/30 p-3">
              <p className="text-xs font-medium text-muted-foreground">
                Recommended Price Range
              </p>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-muted-foreground">Min - Max</p>
                  <p className="text-sm font-semibold">
                    {formatPrice(recommendation.recommended_price_range.min)} -{' '}
                    {formatPrice(recommendation.recommended_price_range.max)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-muted-foreground">Optimal</p>
                  <p className="text-lg font-bold text-success">
                    {formatPrice(recommendation.recommended_price_range.optimal)}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Competition level */}
          {competitionInfo && (
            <div className="flex items-center justify-between rounded-lg border bg-muted/30 p-3">
              <div className="flex items-center gap-2">
                {CompetitionIcon && (
                  <CompetitionIcon
                    className={cn('h-4 w-4', competitionInfo.color)}
                  />
                )}
                <span className="text-sm font-medium">{competitionInfo.label}</span>
              </div>
            </div>
          )}

          {/* Reasoning */}
          {recommendation.category.reasoning && (
            <div className="space-y-1 rounded-lg border bg-primary/5 p-3">
              <p className="text-xs font-medium">AI Reasoning</p>
              <p className="text-xs text-muted-foreground">
                {recommendation.category.reasoning}
              </p>
            </div>
          )}

          {/* View details button */}
          {onViewDetails && (
            <Button
              variant="outline"
              size="sm"
              onClick={onViewDetails}
              className="w-full"
            >
              View Full Details
              <ChevronRight className="ml-2 h-4 w-4" />
            </Button>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}
