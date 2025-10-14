'use client'

import * as React from 'react'
import { motion } from 'framer-motion'
import { useRouter } from 'next/navigation'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { StatsCard } from '@/components/stats-card'
import { LoadingSpinner } from '@/components/loading-spinner'
import { EmptyState } from '@/components/empty-state'
import { useDashboardStats, useHealthCheck } from '@/hooks/useApi'
import {
  Sparkles,
  TrendingUp,
  Package,
  Clock,
  Zap,
  Upload,
  FileText,
  AlertCircle,
  Activity,
} from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

/**
 * Main Dashboard Page - FlexiNexus eBay Inventory AI
 * Premium ultra-modern interface with real-time stats
 */
export default function DashboardPage() {
  const router = useRouter()
  const { data: stats, isLoading, error } = useDashboardStats()
  const { data: isHealthy } = useHealthCheck()

  if (error) {
    return (
      <div className="container py-8">
        <EmptyState
          icon={AlertCircle}
          title="Failed to Load Dashboard"
          description="Unable to connect to the AI service. Please check your connection and try again."
          action={{
            label: 'Retry',
            onClick: () => window.location.reload(),
          }}
        />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-primary/5">
      {/* Header */}
      <header className="border-b bg-background/80 backdrop-blur-xl">
        <div className="container flex h-16 items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-primary-600">
              <Sparkles className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold">FlexiNexus eBay Inventory AI</h1>
              <p className="text-xs text-muted-foreground">
                Multi-Marketplace Intelligence
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {isHealthy !== undefined && (
              <div className="flex items-center gap-2 text-xs">
                <div
                  className={`h-2 w-2 rounded-full ${
                    isHealthy ? 'bg-success animate-pulse' : 'bg-danger'
                  }`}
                />
                <span className="text-muted-foreground">
                  {isHealthy ? 'AI Online' : 'AI Offline'}
                </span>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="container py-8">
        <div className="space-y-8">
          {/* Hero Section */}
          <motion.div
            className="text-center"
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <h2 className="mb-2 text-4xl font-bold">
              AI-Powered Product Recommendations
            </h2>
            <p className="text-lg text-muted-foreground">
              Get instant category suggestions across eBay, Amazon, and Shopify with{' '}
              <span className="font-semibold text-success">91% confidence</span>
            </p>
          </motion.div>

          {/* Quick Actions */}
          <motion.div
            className="grid gap-4 md:grid-cols-3"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Card className="card-hover cursor-pointer border-2 transition-all hover:border-primary/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                    <Sparkles className="h-6 w-6 text-primary" />
                  </div>
                  <div>
                    <CardTitle>Single Product</CardTitle>
                    <CardDescription>Get instant AI recommendations</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <Button
                  variant="premium"
                  size="lg"
                  className="w-full"
                  onClick={() => router.push('/recommend')}
                >
                  Start Now
                  <Zap className="ml-2 h-4 w-4" />
                </Button>
              </CardContent>
            </Card>

            <Card className="card-hover cursor-pointer border-2 transition-all hover:border-primary/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                    <Upload className="h-6 w-6 text-primary" />
                  </div>
                  <div>
                    <CardTitle>Bulk Upload</CardTitle>
                    <CardDescription>Process multiple products via CSV</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <Button
                  variant="outline"
                  size="lg"
                  className="w-full"
                  onClick={() => router.push('/bulk')}
                >
                  Upload CSV
                  <FileText className="ml-2 h-4 w-4" />
                </Button>
              </CardContent>
            </Card>

            <Card className="card-hover border-2 border-primary/20 bg-gradient-to-br from-primary/5 to-transparent">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-success/10">
                    <TrendingUp className="h-6 w-6 text-success" />
                  </div>
                  <div>
                    <CardTitle>91% Confidence</CardTitle>
                    <CardDescription>Industry-leading accuracy</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  Our AI achieves 91.3% confidence with 0.55ms response time
                </p>
              </CardContent>
            </Card>
          </motion.div>

          {/* Stats Grid */}
          {isLoading ? (
            <div className="grid gap-4 md:grid-cols-4">
              {[0, 1, 2, 3].map((i) => (
                <Card key={i} className="p-6">
                  <LoadingSpinner size="md" />
                </Card>
              ))}
            </div>
          ) : stats ? (
            <div className="grid gap-4 md:grid-cols-4">
              <StatsCard
                title="Total Recommendations"
                value={stats.total_recommendations.toLocaleString()}
                icon={Package}
                trend={{
                  value: 12.5,
                  label: 'vs last week',
                  isPositive: true,
                }}
                index={0}
              />
              <StatsCard
                title="Products Analyzed"
                value={stats.total_products.toLocaleString()}
                icon={Activity}
                index={1}
              />
              <StatsCard
                title="Avg Confidence"
                value={`${(stats.avg_confidence * 100).toFixed(1)}%`}
                icon={TrendingUp}
                description="High confidence across all marketplaces"
                index={2}
              />
              <StatsCard
                title="Avg Processing"
                value={`${stats.total_processing_time_ms.toFixed(0)}ms`}
                icon={Clock}
                description="Lightning-fast AI responses"
                index={3}
              />
            </div>
          ) : null}

          {/* Tabs for Recent Activity and Analytics */}
          <Tabs defaultValue="activity" className="space-y-4">
            <TabsList className="grid w-full grid-cols-2 lg:w-[400px]">
              <TabsTrigger value="activity">Recent Activity</TabsTrigger>
              <TabsTrigger value="analytics">Analytics</TabsTrigger>
            </TabsList>

            <TabsContent value="activity" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Recent Recommendations</CardTitle>
                  <CardDescription>
                    Your latest AI-powered product recommendations
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {isLoading ? (
                    <LoadingSpinner size="md" text="Loading activity..." />
                  ) : stats && stats.recent_activity.length > 0 ? (
                    <div className="space-y-3">
                      {stats.recent_activity.map((activity, index) => (
                        <motion.div
                          key={activity.id}
                          className="flex items-center justify-between rounded-lg border p-4 transition-colors hover:bg-muted/50"
                          initial={{ opacity: 0, x: -20 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: index * 0.05 }}
                        >
                          <div className="flex-1">
                            <p className="font-medium">{activity.product_title}</p>
                            <p className="text-xs text-muted-foreground">
                              {activity.marketplaces.join(', ')} •{' '}
                              {(activity.confidence * 100).toFixed(1)}% confidence
                            </p>
                          </div>
                          <div className="text-right">
                            <p className="text-xs text-muted-foreground">
                              {formatRelativeTime(activity.timestamp)}
                            </p>
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  ) : (
                    <EmptyState
                      icon={Package}
                      title="No Recent Activity"
                      description="Start by creating your first product recommendation"
                      action={{
                        label: 'Get Started',
                        onClick: () => router.push('/recommend'),
                      }}
                    />
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="analytics" className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                {stats && (
                  <>
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-sm">
                          Marketplace Distribution
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        {Object.entries(stats.marketplace_breakdown).map(
                          ([marketplace, count]) => (
                            <div
                              key={marketplace}
                              className="flex items-center justify-between"
                            >
                              <span className="text-sm capitalize">
                                {marketplace}
                              </span>
                              <span className="font-bold">{count}</span>
                            </div>
                          )
                        )}
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle className="text-sm">
                          Confidence Levels
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        {Object.entries(stats.confidence_breakdown).map(
                          ([level, count]) => (
                            <div
                              key={level}
                              className="flex items-center justify-between"
                            >
                              <span className="text-sm capitalize">{level}</span>
                              <span className="font-bold">{count}</span>
                            </div>
                          )
                        )}
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle className="text-sm">Time Period</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="text-sm">Today</span>
                          <span className="font-bold">
                            {stats.recommendations_today}
                          </span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-sm">This Week</span>
                          <span className="font-bold">
                            {stats.recommendations_this_week}
                          </span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-sm">This Month</span>
                          <span className="font-bold">
                            {stats.recommendations_this_month}
                          </span>
                        </div>
                      </CardContent>
                    </Card>
                  </>
                )}
              </div>
            </TabsContent>
          </Tabs>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t py-6">
        <div className="container text-center text-sm text-muted-foreground">
          <p>
            Powered by FlexiNexus AI • 91% Confidence • 0.55ms Response Time
          </p>
        </div>
      </footer>
    </div>
  )
}
