/**
 * Mapping Preview Modal Component
 *
 * Shows detailed preview of a mapping before publishing,
 * including warnings, differences, and estimated performance.
 */

'use client'

import React from 'react'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { type MappingPreview, MARKETPLACE_INFO, type TargetMarketplace } from '@/types/inventory-mapping'

interface MappingPreviewModalProps {
  preview: MappingPreview
  isOpen: boolean
  onClose: () => void
  onConfirmPublish: () => void
  isPublishing?: boolean
}

export default function MappingPreviewModal({
  preview,
  isOpen,
  onClose,
  onConfirmPublish,
  isPublishing = false,
}: MappingPreviewModalProps) {
  if (!isOpen) return null

  const marketplaceInfo = MARKETPLACE_INFO[preview.target_marketplace as TargetMarketplace]
  const hasWarnings = preview.warnings && preview.warnings.length > 0

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-3xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="p-6 border-b">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-2xl font-bold">Mapping Preview</h2>
              <p className="text-sm text-gray-500 mt-1">
                Review before publishing to {marketplaceInfo?.icon} {marketplaceInfo?.name}
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={onClose}>
              ✕
            </Button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Product Information */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Product Information</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <p className="text-sm text-gray-500">eBay Item</p>
                <p className="font-medium">{preview.ebay_item_title || preview.ebay_item_id}</p>
                <p className="text-xs text-gray-400 font-mono">{preview.ebay_item_id}</p>
              </div>

              <Separator />

              <div>
                <p className="text-sm text-gray-500">Target Product</p>
                <p className="font-medium">
                  {preview.target_product_title || preview.target_product_id}
                </p>
                <p className="text-xs text-gray-400 font-mono">{preview.target_product_id}</p>
              </div>

              <Separator />

              <div>
                <p className="text-sm text-gray-500">Target Marketplace</p>
                <Badge className={marketplaceInfo?.color || 'bg-gray-500'}>
                  {marketplaceInfo?.icon} {marketplaceInfo?.name || preview.target_marketplace}
                </Badge>
              </div>
            </CardContent>
          </Card>

          {/* Warnings */}
          {hasWarnings && (
            <Card className="border-yellow-300 bg-yellow-50">
              <CardHeader>
                <CardTitle className="text-lg text-yellow-800 flex items-center gap-2">
                  ⚠️ Warnings ({preview.warnings.length})
                </CardTitle>
                <CardDescription className="text-yellow-700">
                  Please review these warnings before publishing
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {preview.warnings.map((warning, index) => (
                    <li key={index} className="text-sm text-yellow-800 flex items-start">
                      <span className="mr-2 mt-0.5">•</span>
                      <span>{warning}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {/* Key Differences */}
          {preview.key_differences && Object.keys(preview.key_differences).length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Key Differences</CardTitle>
                <CardDescription>
                  Differences between eBay item and target product
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {Object.entries(preview.key_differences).map(([key, value]) => (
                    <div key={key} className="flex justify-between items-center">
                      <span className="text-sm text-gray-600 capitalize">
                        {key.replace(/_/g, ' ')}:
                      </span>
                      <span className="text-sm font-medium">
                        {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                      </span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Estimated Performance */}
          {preview.estimated_performance && (
            <Card className="border-green-300 bg-green-50">
              <CardHeader>
                <CardTitle className="text-lg text-green-800">
                  📊 Estimated Performance
                </CardTitle>
                <CardDescription className="text-green-700">
                  Expected metrics after mapping
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {preview.estimated_performance.views_per_day && (
                    <div className="text-center p-3 bg-white rounded-lg">
                      <p className="text-2xl font-bold text-green-700">
                        {preview.estimated_performance.views_per_day}
                      </p>
                      <p className="text-xs text-gray-600">Views/Day</p>
                    </div>
                  )}
                  {preview.estimated_performance.conversion_rate && (
                    <div className="text-center p-3 bg-white rounded-lg">
                      <p className="text-2xl font-bold text-green-700">
                        {(preview.estimated_performance.conversion_rate * 100).toFixed(1)}%
                      </p>
                      <p className="text-xs text-gray-600">Conversion Rate</p>
                    </div>
                  )}
                  {preview.estimated_performance.revenue_potential && (
                    <div className="text-center p-3 bg-white rounded-lg">
                      <p className="text-2xl font-bold text-green-700">
                        ${preview.estimated_performance.revenue_potential.toFixed(0)}
                      </p>
                      <p className="text-xs text-gray-600">Revenue Potential</p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Ready to Publish Indicator */}
          {!hasWarnings && (
            <div className="bg-green-50 border border-green-300 rounded-lg p-4 text-center">
              <p className="text-green-800 font-medium">✓ Ready to Publish</p>
              <p className="text-sm text-green-700 mt-1">
                No warnings detected. You can safely publish this mapping.
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-6 border-t bg-gray-50 flex gap-3 justify-end">
          <Button variant="outline" onClick={onClose} disabled={isPublishing}>
            Cancel
          </Button>
          <Button
            variant="default"
            onClick={onConfirmPublish}
            disabled={isPublishing}
            className={hasWarnings ? 'bg-yellow-600 hover:bg-yellow-700' : ''}
          >
            {isPublishing ? (
              <>
                <span className="animate-spin mr-2">⏳</span>
                Publishing...
              </>
            ) : hasWarnings ? (
              'Publish Anyway'
            ) : (
              'Confirm & Publish'
            )}
          </Button>
        </div>
      </div>
    </div>
  )
}
