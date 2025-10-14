'use client'

import * as React from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { MarketplaceCard } from '@/components/marketplace-card'
import { AIProcessingAnimation } from '@/components/loading-spinner'
import { useRecommendation } from '@/hooks/useApi'
import {
  ArrowLeft,
  Sparkles,
  Package,
  DollarSign,
  Tag,
  FileText,
  CheckCircle2,
  Lightbulb,
} from 'lucide-react'
import type { ProductFormData, RecommendationResult } from '@/types'

/**
 * Single Product Recommendation Page
 * Premium multi-step form with AI-powered recommendations
 */
export default function RecommendPage() {
  const router = useRouter()
  const { mutate: getRecommendation, isPending, data: result } = useRecommendation()
  const [step, setStep] = React.useState<'form' | 'processing' | 'results'>('form')

  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
  } = useForm<ProductFormData>({
    defaultValues: {
      title: '',
      description: '',
      price: '',
      brand: '',
      condition: 'new',
      features: '',
    },
  })

  const onSubmit = async (data: ProductFormData) => {
    setStep('processing')

    // Convert form data to ProductInput
    const productInput = {
      title: data.title,
      description: data.description,
      price: data.price ? parseFloat(data.price) : undefined,
      brand: data.brand || undefined,
      condition: data.condition,
      features: data.features
        ? data.features.split('\n').filter((f) => f.trim())
        : undefined,
    }

    getRecommendation(productInput, {
      onSuccess: () => {
        setStep('results')
      },
      onError: () => {
        setStep('form')
      },
    })
  }

  const handleReset = () => {
    setStep('form')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-primary/5">
      {/* Header */}
      <header className="border-b bg-background/80 backdrop-blur-xl">
        <div className="container flex h-16 items-center gap-4">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => router.push('/')}
          >
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Dashboard
          </Button>
          <Separator orientation="vertical" className="h-6" />
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-primary-600">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <h1 className="text-lg font-bold">Single Product Recommendation</h1>
          </div>
        </div>
      </header>

      <main className="container py-8">
        <AnimatePresence mode="wait">
          {/* Step 1: Form */}
          {step === 'form' && (
            <motion.div
              key="form"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <div className="mx-auto max-w-3xl">
                <div className="mb-8 text-center">
                  <h2 className="mb-2 text-3xl font-bold">
                    Describe Your Product
                  </h2>
                  <p className="text-muted-foreground">
                    Provide product details and our AI will recommend the best
                    categories across multiple marketplaces
                  </p>
                </div>

                <Card className="shadow-premium">
                  <CardHeader>
                    <CardTitle>Product Information</CardTitle>
                    <CardDescription>
                      Fill in as many details as possible for better AI recommendations
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
                      {/* Product Title */}
                      <div className="space-y-2">
                        <Label htmlFor="title" className="flex items-center gap-2">
                          <Package className="h-4 w-4" />
                          Product Title *
                        </Label>
                        <Input
                          id="title"
                          placeholder="e.g., Wireless Bluetooth Headphones with Noise Cancellation"
                          {...register('title', {
                            required: 'Product title is required',
                            minLength: {
                              value: 5,
                              message: 'Title must be at least 5 characters',
                            },
                          })}
                          className={errors.title ? 'border-danger' : ''}
                        />
                        {errors.title && (
                          <p className="text-xs text-danger">
                            {errors.title.message}
                          </p>
                        )}
                      </div>

                      {/* Product Description */}
                      <div className="space-y-2">
                        <Label htmlFor="description" className="flex items-center gap-2">
                          <FileText className="h-4 w-4" />
                          Description
                        </Label>
                        <Textarea
                          id="description"
                          placeholder="Provide a detailed description of your product, including key features, materials, and use cases..."
                          rows={4}
                          {...register('description')}
                        />
                        <p className="text-xs text-muted-foreground">
                          More details = better recommendations
                        </p>
                      </div>

                      {/* Price and Brand Row */}
                      <div className="grid gap-4 md:grid-cols-2">
                        <div className="space-y-2">
                          <Label htmlFor="price" className="flex items-center gap-2">
                            <DollarSign className="h-4 w-4" />
                            Price (USD)
                          </Label>
                          <Input
                            id="price"
                            type="number"
                            step="0.01"
                            placeholder="29.99"
                            {...register('price')}
                          />
                        </div>

                        <div className="space-y-2">
                          <Label htmlFor="brand" className="flex items-center gap-2">
                            <Tag className="h-4 w-4" />
                            Brand
                          </Label>
                          <Input
                            id="brand"
                            placeholder="e.g., Sony, Apple, Generic"
                            {...register('brand')}
                          />
                        </div>
                      </div>

                      {/* Features */}
                      <div className="space-y-2">
                        <Label htmlFor="features" className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4" />
                          Key Features
                        </Label>
                        <Textarea
                          id="features"
                          placeholder="Enter one feature per line:
Bluetooth 5.0 connectivity
40-hour battery life
Active noise cancellation
Foldable design"
                          rows={5}
                          {...register('features')}
                        />
                        <p className="text-xs text-muted-foreground">
                          One feature per line
                        </p>
                      </div>

                      {/* Submit Button */}
                      <div className="flex gap-3">
                        <Button
                          type="button"
                          variant="outline"
                          size="lg"
                          onClick={() => router.push('/')}
                          className="flex-1"
                        >
                          Cancel
                        </Button>
                        <Button
                          type="submit"
                          variant="premium"
                          size="lg"
                          className="flex-1"
                          disabled={isPending}
                        >
                          Get AI Recommendations
                          <Sparkles className="ml-2 h-4 w-4" />
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>
              </div>
            </motion.div>
          )}

          {/* Step 2: Processing */}
          {step === 'processing' && (
            <motion.div
              key="processing"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.3 }}
              className="mx-auto max-w-2xl"
            >
              <Card className="shadow-premium">
                <CardContent className="py-12">
                  <AIProcessingAnimation text="AI is analyzing your product across multiple marketplaces..." />
                  <div className="mt-8 space-y-2 text-center">
                    <p className="text-sm text-muted-foreground">
                      • Analyzing product attributes
                    </p>
                    <p className="text-sm text-muted-foreground">
                      • Matching with marketplace categories
                    </p>
                    <p className="text-sm text-muted-foreground">
                      • Calculating confidence scores
                    </p>
                    <p className="text-sm text-muted-foreground">
                      • Generating business insights
                    </p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Step 3: Results */}
          {step === 'results' && result && (
            <motion.div
              key="results"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
              className="space-y-6"
            >
              {/* Results Header */}
              <div className="text-center">
                <motion.div
                  className="mb-4 inline-flex h-16 w-16 items-center justify-center rounded-full bg-success/10"
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: 'spring', delay: 0.1 }}
                >
                  <CheckCircle2 className="h-8 w-8 text-success" />
                </motion.div>
                <h2 className="mb-2 text-3xl font-bold">
                  AI Recommendations Ready!
                </h2>
                <p className="text-muted-foreground">
                  Overall Confidence:{' '}
                  <span className="font-semibold text-success">
                    {(result.overall_confidence * 100).toFixed(1)}%
                  </span>{' '}
                  • Processing Time: {result.processing_time_ms.toFixed(0)}ms
                </p>
              </div>

              {/* Marketplace Cards */}
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                {result.recommendations.map((recommendation, index) => (
                  <MarketplaceCard
                    key={recommendation.marketplace}
                    recommendation={recommendation}
                    index={index}
                  />
                ))}
              </div>

              {/* Business Insights */}
              {result.insights && result.insights.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Lightbulb className="h-5 w-5 text-warning" />
                      Business Insights
                    </CardTitle>
                    <CardDescription>
                      AI-powered recommendations to optimize your listing
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {result.insights.map((insight, index) => (
                        <motion.div
                          key={index}
                          className="rounded-lg border p-4"
                          initial={{ opacity: 0, x: -20 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: index * 0.05 }}
                        >
                          <div className="flex items-start gap-3">
                            <div
                              className={`mt-0.5 h-2 w-2 rounded-full ${
                                insight.impact === 'high'
                                  ? 'bg-danger'
                                  : insight.impact === 'medium'
                                    ? 'bg-warning'
                                    : 'bg-success'
                              }`}
                            />
                            <div className="flex-1">
                              <p className="font-medium">{insight.title}</p>
                              <p className="text-sm text-muted-foreground">
                                {insight.description}
                              </p>
                            </div>
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Actions */}
              <div className="flex gap-3">
                <Button
                  variant="outline"
                  size="lg"
                  onClick={handleReset}
                  className="flex-1"
                >
                  Analyze Another Product
                </Button>
                <Button
                  variant="premium"
                  size="lg"
                  onClick={() => router.push('/')}
                  className="flex-1"
                >
                  Back to Dashboard
                </Button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  )
}
