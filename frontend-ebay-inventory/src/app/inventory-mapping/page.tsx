/**
 * eBay Inventory Mapping - Main Page
 *
 * Complete workflow: Input → Recommendations → Preview → Publish
 *
 * Features:
 * - Search for eBay item mapping recommendations
 * - Preview mappings before publishing
 * - Publish mappings with confirmation
 * - View success results
 */

'use client'

import React, { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useToast } from '@/hooks/use-toast'
import RecommendationsList from '@/components/inventory-mapping/RecommendationsList'
import MappingPreviewModal from '@/components/inventory-mapping/MappingPreviewModal'
import PublishSuccessCard from '@/components/inventory-mapping/PublishSuccessCard'
import {
  getMappingRecommendations,
  previewMapping,
  publishMapping,
  isValidEbayItemId,
  formatEbayItemId,
} from '@/lib/inventory-mapping-api'
import {
  type MappingRecommendation,
  type MappingPreview,
  type PublishResult,
  type TargetMarketplace,
  type WorkflowStep,
  type RecommendResponse,
  type PreviewResponse,
  MARKETPLACE_INFO,
} from '@/types/inventory-mapping'

export default function InventoryMappingPage() {
  const { toast } = useToast()

  // Workflow state
  const [currentStep, setCurrentStep] = useState<WorkflowStep>('input')
  const [ebayItemId, setEbayItemId] = useState('')
  const [selectedMarketplace, setSelectedMarketplace] = useState<TargetMarketplace>('AMAZON')

  // Data state
  const [recommendationsData, setRecommendationsData] = useState<RecommendResponse | null>(null)
  const [selectedRecommendation, setSelectedRecommendation] = useState<MappingRecommendation | null>(null)
  const [previewData, setPreviewData] = useState<MappingPreview | null>(null)
  const [publishResult, setPublishResult] = useState<PublishResult | null>(null)

  // UI state
  const [isLoading, setIsLoading] = useState(false)
  const [isPreviewModalOpen, setIsPreviewModalOpen] = useState(false)

  // ===========================================================================
  // Step 1: Get Recommendations
  // ===========================================================================

  const handleGetRecommendations = async () => {
    // Validation
    if (!ebayItemId.trim()) {
      toast({
        title: 'Error',
        description: 'Please enter an eBay Item ID',
        variant: 'destructive',
      })
      return
    }

    if (!isValidEbayItemId(ebayItemId)) {
      toast({
        title: 'Invalid Format',
        description: 'eBay Item ID should be in format: v1|123456789|0',
        variant: 'destructive',
      })
      return
    }

    setIsLoading(true)

    try {
      const response = await getMappingRecommendations({
        ebay_item_id: ebayItemId,
        target_marketplace: selectedMarketplace,
        limit: 20,
        min_confidence: 0.5,
      })

      setRecommendationsData(response)
      setCurrentStep('recommendations')

      toast({
        title: 'Success',
        description: `Found ${response.total_count} recommendations`,
      })
    } catch (error: any) {
      console.error('Failed to get recommendations:', error)
      toast({
        title: 'Error',
        description: error.message || 'Failed to get recommendations',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
    }
  }

  // ===========================================================================
  // Step 2: Preview Recommendation
  // ===========================================================================

  const handlePreviewRecommendation = async (recommendation: MappingRecommendation) => {
    setSelectedRecommendation(recommendation)
    setIsLoading(true)

    try {
      const response: PreviewResponse = await previewMapping({
        ebay_item_id: ebayItemId,
        target_marketplace: recommendation.target_marketplace,
        target_product_id: recommendation.target_product_id,
      })

      setPreviewData(response.preview)
      setIsPreviewModalOpen(true)

      if (response.warnings_count > 0) {
        toast({
          title: 'Preview Loaded',
          description: `${response.warnings_count} warning(s) found. Review carefully.`,
          variant: 'default',
        })
      }
    } catch (error: any) {
      console.error('Failed to preview mapping:', error)
      toast({
        title: 'Error',
        description: error.message || 'Failed to preview mapping',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
    }
  }

  // ===========================================================================
  // Step 3: Publish Mapping
  // ===========================================================================

  const handlePublishMapping = async () => {
    if (!selectedRecommendation) return

    setIsLoading(true)

    try {
      const response = await publishMapping({
        ebay_item_id: ebayItemId,
        target_marketplace: selectedRecommendation.target_marketplace,
        target_product_id: selectedRecommendation.target_product_id,
        sync_enabled: true,
        confirm: true, // REQUIRED!
      })

      setPublishResult(response.result)
      setCurrentStep('complete')
      setIsPreviewModalOpen(false)

      toast({
        title: 'Published Successfully',
        description: response.message,
      })
    } catch (error: any) {
      console.error('Failed to publish mapping:', error)
      toast({
        title: 'Publishing Failed',
        description: error.message || 'Failed to publish mapping',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
    }
  }

  // ===========================================================================
  // Reset Workflow
  // ===========================================================================

  const handleReset = () => {
    setCurrentStep('input')
    setEbayItemId('')
    setRecommendationsData(null)
    setSelectedRecommendation(null)
    setPreviewData(null)
    setPublishResult(null)
    setIsPreviewModalOpen(false)
  }

  // ===========================================================================
  // Render
  // ===========================================================================

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-bold mb-2">eBay Inventory Mapping</h1>
        <p className="text-gray-600">
          Map your eBay items to other marketplaces with AI-powered recommendations
        </p>
      </div>

      {/* Workflow Progress */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          {(['input', 'recommendations', 'preview', 'complete'] as WorkflowStep[]).map(
            (step, index, array) => (
              <React.Fragment key={step}>
                <div className="flex flex-col items-center">
                  <div
                    className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold ${
                      currentStep === step
                        ? 'bg-blue-600 text-white'
                        : index < array.indexOf(currentStep)
                        ? 'bg-green-600 text-white'
                        : 'bg-gray-200 text-gray-500'
                    }`}
                  >
                    {index < array.indexOf(currentStep) ? '✓' : index + 1}
                  </div>
                  <span className="text-xs mt-2 capitalize">{step}</span>
                </div>
                {index < array.length - 1 && (
                  <div
                    className={`flex-1 h-1 mx-2 ${
                      index < array.indexOf(currentStep) ? 'bg-green-600' : 'bg-gray-200'
                    }`}
                  />
                )}
              </React.Fragment>
            )
          )}
        </div>
      </div>

      {/* Step 1: Input */}
      {currentStep === 'input' && (
        <Card>
          <CardHeader>
            <CardTitle>Search for Mapping Recommendations</CardTitle>
            <CardDescription>
              Enter your eBay Item ID to find matching products on other marketplaces
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* eBay Item ID Input */}
            <div>
              <Label htmlFor="ebayItemId">eBay Item ID</Label>
              <Input
                id="ebayItemId"
                placeholder="v1|285612345678|0"
                value={ebayItemId}
                onChange={(e) => setEbayItemId(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleGetRecommendations()}
                className="font-mono"
              />
              <p className="text-xs text-gray-500 mt-1">
                Format: v1|item_id|version (e.g., v1|285612345678|0)
              </p>
            </div>

            {/* Marketplace Selection */}
            <div>
              <Label>Target Marketplace</Label>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-2 mt-2">
                {(Object.keys(MARKETPLACE_INFO) as TargetMarketplace[]).map((marketplace) => {
                  const info = MARKETPLACE_INFO[marketplace]
                  return (
                    <Button
                      key={marketplace}
                      variant={selectedMarketplace === marketplace ? 'default' : 'outline'}
                      onClick={() => setSelectedMarketplace(marketplace)}
                      className="justify-start"
                    >
                      {info.icon} {info.name}
                    </Button>
                  )
                })}
              </div>
            </div>

            {/* Search Button */}
            <Button
              onClick={handleGetRecommendations}
              disabled={isLoading || !ebayItemId.trim()}
              className="w-full"
              size="lg"
            >
              {isLoading ? 'Searching...' : 'Get Recommendations'}
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Step 2: Recommendations List */}
      {currentStep === 'recommendations' && recommendationsData && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-2xl font-bold">Recommendations</h2>
            <Button variant="outline" onClick={handleReset}>
              New Search
            </Button>
          </div>

          <RecommendationsList
            recommendations={recommendationsData.recommendations}
            queryTimeMs={recommendationsData.query_time_ms}
            onPreview={handlePreviewRecommendation}
            onPublish={(rec) => {
              // Quick publish shortcut
              setSelectedRecommendation(rec)
              handlePreviewRecommendation(rec)
            }}
            isLoading={isLoading}
          />
        </div>
      )}

      {/* Step 3: Preview Modal */}
      {previewData && (
        <MappingPreviewModal
          preview={previewData}
          isOpen={isPreviewModalOpen}
          onClose={() => setIsPreviewModalOpen(false)}
          onConfirmPublish={handlePublishMapping}
          isPublishing={isLoading}
        />
      )}

      {/* Step 4: Success */}
      {currentStep === 'complete' && publishResult && (
        <div className="space-y-4">
          <PublishSuccessCard result={publishResult} onCreateAnother={handleReset} />
        </div>
      )}
    </div>
  )
}
