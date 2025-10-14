/**
 * useToast Hook
 *
 * Simple toast notification hook for user feedback.
 */

'use client'

import { useState, useCallback } from 'react'

export interface Toast {
  id: string
  title: string
  description?: string
  variant?: 'default' | 'destructive'
  duration?: number
}

interface ToastOptions {
  title: string
  description?: string
  variant?: 'default' | 'destructive'
  duration?: number
}

let toastIdCounter = 0

const generateToastId = () => {
  toastIdCounter += 1
  return `toast-${toastIdCounter}-${Date.now()}`
}

// Global toast state (simple implementation)
const toastListeners: Set<(toasts: Toast[]) => void> = new Set()
let toasts: Toast[] = []

const notifyListeners = () => {
  toastListeners.forEach((listener) => listener([...toasts]))
}

const addToast = (options: ToastOptions) => {
  const id = generateToastId()
  const toast: Toast = {
    id,
    title: options.title,
    description: options.description,
    variant: options.variant || 'default',
    duration: options.duration || 3000,
  }

  toasts = [...toasts, toast]
  notifyListeners()

  // Auto-remove after duration
  const duration = toast.duration || 3000
  if (duration > 0) {
    setTimeout(() => {
      removeToast(id)
    }, duration)
  }

  return id
}

const removeToast = (id: string) => {
  toasts = toasts.filter((t) => t.id !== id)
  notifyListeners()
}

export function useToast() {
  const [toastList, setToastList] = useState<Toast[]>([])

  // Subscribe to toast updates
  const [isSubscribed, setIsSubscribed] = useState(false)

  if (!isSubscribed) {
    toastListeners.add(setToastList)
    setIsSubscribed(true)
  }

  const toast = useCallback((options: ToastOptions) => {
    return addToast(options)
  }, [])

  const dismiss = useCallback((id: string) => {
    removeToast(id)
  }, [])

  return {
    toast,
    toasts: toastList,
    dismiss,
  }
}
