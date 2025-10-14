'use client'

import * as React from 'react'
import { motion } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

interface EmptyStateProps {
  icon: LucideIcon
  title: string
  description: string
  action?: {
    label: string
    onClick: () => void
  }
  className?: string
}

/**
 * Premium empty state component
 * Shows when there's no data with a call to action
 */
export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  return (
    <motion.div
      className={cn(
        'flex flex-col items-center justify-center py-16 text-center',
        className
      )}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      {/* Icon with background */}
      <motion.div
        className="mb-6 flex h-20 w-20 items-center justify-center rounded-full bg-muted"
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ delay: 0.1, type: 'spring', stiffness: 200 }}
      >
        <Icon className="h-10 w-10 text-muted-foreground" />
      </motion.div>

      {/* Title */}
      <h3 className="mb-2 text-xl font-semibold">{title}</h3>

      {/* Description */}
      <p className="mb-6 max-w-md text-sm text-muted-foreground">
        {description}
      </p>

      {/* Action button */}
      {action && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          <Button onClick={action.onClick} size="lg" variant="premium">
            {action.label}
          </Button>
        </motion.div>
      )}
    </motion.div>
  )
}
