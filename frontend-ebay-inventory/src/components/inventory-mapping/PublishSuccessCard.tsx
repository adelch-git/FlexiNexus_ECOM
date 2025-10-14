/**
 * Publish Success Card Component
 *
 * Displays success message and details after publishing a mapping.
 */

'use client'

import React from 'react'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { type PublishResult, MARKETPLACE_INFO, type TargetMarketplace } from '@/types/inventory-mapping'
import { getProductUrl } from '@/lib/inventory-mapping-api'

interface PublishSuccessCardProps {
  result: PublishResult
  onViewDetails?: () => void
  onCreateAnother: () => void
}

export default function PublishSuccessCard({
  result,
  onViewDetails,
  onCreateAnother,
}: PublishSuccessCardProps) {
  const marketplaceInfo = MARKETPLACE_INFO[result.target_marketplace as TargetMarketplace]
  const productUrl = getProductUrl(result.target_marketplace, result.target_product_id)
  const hasErrors = result.errors && result.errors.length > 0

  return (
    <Card className="border-green-300 shadow-lg">
      <CardHeader className="bg-green-50">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-full bg-green-500 flex items-center justify-center text-white text-2xl">
            ✓
          </div>
          <div>
            <CardTitle className="text-xl text-green-800">
              {hasErrors ? 'Mapping Published with Warnings' : 'Mapping Published Successfully!'}
            </CardTitle>
            <p className="text-sm text-green-700 mt-1">
              Your eBay item is now mapped to {marketplaceInfo?.name}
            </p>
          </div>
        </div>
      </CardHeader>

      <CardContent className="pt-6 space-y-4">
        {/* Mapping ID */}
        <div className="bg-gray-50 rounded-lg p-4">
          <p className="text-sm text-gray-500 mb-1">Mapping ID</p>
          <p className="font-mono text-sm font-bold">{result.mapping_id}</p>
        </div>

        {/* Details Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* eBay Item */}
          <div>
            <p className="text-sm text-gray-500 mb-1">eBay Item ID</p>
            <p className="font-mono text-sm">{result.ebay_item_id}</p>
          </div>

          {/* Target Product */}
          <div>
            <p className="text-sm text-gray-500 mb-1">Target Product</p>
            <a
              href={productUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="font-mono text-sm text-blue-600 hover:underline"
            >
              {result.target_product_id} ↗
            </a>
          </div>

          {/* Marketplace */}
          <div>
            <p className="text-sm text-gray-500 mb-1">Marketplace</p>
            <Badge className={marketplaceInfo?.color || 'bg-gray-500'}>
              {marketplaceInfo?.icon} {marketplaceInfo?.name}
            </Badge>
          </div>

          {/* Status */}
          <div>
            <p className="text-sm text-gray-500 mb-1">Status</p>
            <Badge variant={result.status === 'SUCCESS' ? 'default' : 'outline'}>
              {result.status}
            </Badge>
          </div>

          {/* Sync Status */}
          <div>
            <p className="text-sm text-gray-500 mb-1">Auto-Sync</p>
            <Badge variant={result.sync_enabled ? 'default' : 'outline'}>
              {result.sync_enabled ? '✓ Enabled' : '✗ Disabled'}
            </Badge>
          </div>

          {/* Published At */}
          {result.published_at && (
            <div>
              <p className="text-sm text-gray-500 mb-1">Published At</p>
              <p className="text-sm">
                {new Date(result.published_at).toLocaleString()}
              </p>
            </div>
          )}
        </div>

        {/* Sync Explanation */}
        {result.sync_enabled && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-sm text-blue-800 font-medium">🔄 Auto-Sync Enabled</p>
            <p className="text-sm text-blue-700 mt-1">
              Inventory levels, prices, and product details will be automatically synchronized
              between eBay and {marketplaceInfo?.name}.
            </p>
          </div>
        )}

        {/* Errors (if any) */}
        {hasErrors && (
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p className="text-sm text-yellow-800 font-medium mb-2">
              ⚠️ Warnings ({result.errors.length})
            </p>
            <ul className="space-y-1">
              {result.errors.map((error, index) => (
                <li key={index} className="text-sm text-yellow-700 flex items-start">
                  <span className="mr-2">•</span>
                  <span>{error}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Success Tips */}
        {!hasErrors && (
          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
            <p className="text-sm text-green-800 font-medium">💡 Next Steps</p>
            <ul className="mt-2 space-y-1">
              <li className="text-sm text-green-700">
                • Monitor your inventory levels across platforms
              </li>
              <li className="text-sm text-green-700">
                • Review sync logs to ensure data consistency
              </li>
              <li className="text-sm text-green-700">
                • Update product details if needed (will sync automatically)
              </li>
            </ul>
          </div>
        )}
      </CardContent>

      <CardFooter className="bg-gray-50 flex gap-3 justify-end">
        {onViewDetails && (
          <Button variant="outline" onClick={onViewDetails}>
            View Details
          </Button>
        )}
        <Button variant="default" onClick={onCreateAnother}>
          Create Another Mapping
        </Button>
      </CardFooter>
    </Card>
  )
}
