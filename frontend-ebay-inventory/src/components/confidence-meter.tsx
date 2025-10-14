'use client'

import * as React from 'react'
import { motion } from 'framer-motion'
import { cn, formatConfidence, getConfidenceLevel } from '@/lib/utils'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { TrendingUp, AlertTriangle, AlertCircle } from 'lucide-react'

interface ConfidenceMeterProps {
  score: number
  showLabel?: boolean
  showBadge?: boolean
  showIcon?: boolean
  size?: 'sm' | 'md' | 'lg'
  animated?: boolean
  className?: string
}

/**
 * Premium confidence meter component with visual indicators
 * Shows AI confidence score with color-coded progress bar and optional badge
 */
export function ConfidenceMeter({
  score,
  showLabel = true,
  showBadge = true,
  showIcon = true,
  size = 'md',
  animated = true,
  className,
}: ConfidenceMeterProps) {
  const level = getConfidenceLevel(score)
  const percentage = score * 100

  const sizeClasses = {
    sm: 'h-1.5',
    md: 'h-2',
    lg: 'h-3',
  }

  const textSizeClasses = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base',
  }

  const levelConfig = {
    high: {
      color: 'bg-success',
      badgeVariant: 'success' as const,
      icon: TrendingUp,
      label: 'High Confidence',
      description: 'Excellent match',
    },
    medium: {
      color: 'bg-warning',
      badgeVariant: 'warning' as const,
      icon: AlertTriangle,
      label: 'Medium Confidence',
      description: 'Good match',
    },
    low: {
      color: 'bg-danger',
      badgeVariant: 'danger' as const,
      icon: AlertCircle,
      label: 'Low Confidence',
      description: 'Needs review',
    },
  }

  const config = levelConfig[level]
  const Icon = config.icon

  const progressBar = (
    <Progress
      value={percentage}
      className={cn(sizeClasses[size], className)}
    />
  )

  return (
    <div className="space-y-2">
      {/* Header with label and badge */}
      {(showLabel || showBadge) && (
        <div className="flex items-center justify-between gap-2">
          {showLabel && (
            <div className="flex items-center gap-2">
              {showIcon && (
                <Icon
                  className={cn(
                    'h-4 w-4',
                    level === 'high' && 'text-success',
                    level === 'medium' && 'text-warning',
                    level === 'low' && 'text-danger'
                  )}
                />
              )}
              <span className={cn('font-medium', textSizeClasses[size])}>
                {formatConfidence(score)}
              </span>
            </div>
          )}
          {showBadge && (
            <Badge variant={config.badgeVariant} className="text-xs">
              {config.label}
            </Badge>
          )}
        </div>
      )}

      {/* Progress bar */}
      {animated ? (
        <motion.div
          initial={{ width: 0, opacity: 0 }}
          animate={{ width: '100%', opacity: 1 }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
        >
          {progressBar}
        </motion.div>
      ) : (
        progressBar
      )}

      {/* Description text */}
      {size !== 'sm' && (
        <p className="text-xs text-muted-foreground">{config.description}</p>
      )}
    </div>
  )
}

/**
 * Circular confidence meter variant for compact displays
 */
export function CircularConfidenceMeter({
  score,
  size = 60,
  strokeWidth = 6,
  showPercentage = true,
}: {
  score: number
  size?: number
  strokeWidth?: number
  showPercentage?: boolean
}) {
  const level = getConfidenceLevel(score)
  const percentage = score * 100
  const radius = (size - strokeWidth) / 2
  const circumference = radius * 2 * Math.PI
  const offset = circumference - (percentage / 100) * circumference

  const colorMap = {
    high: '#10b981',
    medium: '#f59e0b',
    low: '#ef4444',
  }

  const color = colorMap[level]

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={size} height={size} className="transform -rotate-90">
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="currentColor"
          strokeWidth={strokeWidth}
          fill="none"
          className="text-muted/20"
        />
        {/* Progress circle */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 1, ease: 'easeOut' }}
        />
      </svg>
      {showPercentage && (
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm font-bold">{percentage.toFixed(0)}%</span>
        </div>
      )}
    </div>
  )
}
