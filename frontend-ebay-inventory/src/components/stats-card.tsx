'use client'

import * as React from 'react'
import { motion } from 'framer-motion'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { LucideIcon } from 'lucide-react'

interface StatsCardProps {
  title: string
  value: string | number
  description?: string
  icon: LucideIcon
  trend?: {
    value: number
    label: string
    isPositive?: boolean
  }
  index?: number
  className?: string
}

/**
 * Premium statistics card for dashboard
 * Displays key metrics with icons, trends, and smooth animations
 */
export function StatsCard({
  title,
  value,
  description,
  icon: Icon,
  trend,
  index = 0,
  className,
}: StatsCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3, delay: index * 0.05 }}
    >
      <Card className={cn('card-hover overflow-hidden', className)}>
        <CardContent className="p-6">
          <div className="flex items-start justify-between">
            <div className="flex-1 space-y-3">
              {/* Title */}
              <p className="text-sm font-medium text-muted-foreground">
                {title}
              </p>

              {/* Value */}
              <motion.p
                className="text-3xl font-bold"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: index * 0.05 + 0.1 }}
              >
                {value}
              </motion.p>

              {/* Description or trend */}
              {description && (
                <p className="text-xs text-muted-foreground">{description}</p>
              )}

              {trend && (
                <div className="flex items-center gap-1">
                  <span
                    className={cn(
                      'text-xs font-medium',
                      trend.isPositive !== false
                        ? 'text-success'
                        : 'text-danger'
                    )}
                  >
                    {trend.isPositive !== false ? '+' : '-'}
                    {Math.abs(trend.value)}%
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {trend.label}
                  </span>
                </div>
              )}
            </div>

            {/* Icon */}
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <Icon className="h-6 w-6 text-primary" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  )
}

/**
 * Compact stats card variant for smaller spaces
 */
export function CompactStatsCard({
  label,
  value,
  icon: Icon,
  color = 'primary',
  className,
}: {
  label: string
  value: string | number
  icon: LucideIcon
  color?: 'primary' | 'success' | 'warning' | 'danger'
  className?: string
}) {
  const colorClasses = {
    primary: 'bg-primary/10 text-primary',
    success: 'bg-success/10 text-success',
    warning: 'bg-warning/10 text-warning',
    danger: 'bg-danger/10 text-danger',
  }

  return (
    <div
      className={cn(
        'flex items-center gap-3 rounded-lg border bg-card p-4',
        className
      )}
    >
      <div
        className={cn(
          'flex h-10 w-10 items-center justify-center rounded-lg',
          colorClasses[color]
        )}
      >
        <Icon className="h-5 w-5" />
      </div>
      <div className="flex-1">
        <p className="text-xs text-muted-foreground">{label}</p>
        <p className="text-lg font-bold">{value}</p>
      </div>
    </div>
  )
}

/**
 * Animated counter for stats
 */
export function AnimatedCounter({
  value,
  duration = 1000,
  className,
}: {
  value: number
  duration?: number
  className?: string
}) {
  const [count, setCount] = React.useState(0)

  React.useEffect(() => {
    let startTime: number
    let animationFrame: number

    const animate = (timestamp: number) => {
      if (!startTime) startTime = timestamp
      const progress = timestamp - startTime

      if (progress < duration) {
        const percentage = progress / duration
        const currentCount = Math.floor(value * percentage)
        setCount(currentCount)
        animationFrame = requestAnimationFrame(animate)
      } else {
        setCount(value)
      }
    }

    animationFrame = requestAnimationFrame(animate)

    return () => {
      if (animationFrame) {
        cancelAnimationFrame(animationFrame)
      }
    }
  }, [value, duration])

  return <span className={className}>{count.toLocaleString()}</span>
}
