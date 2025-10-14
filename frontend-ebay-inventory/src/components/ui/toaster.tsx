'use client'

import { Toaster as HotToaster } from 'react-hot-toast'

/**
 * Premium toast notification system using react-hot-toast
 */
export function Toaster() {
  return (
    <HotToaster
      position="top-right"
      reverseOrder={false}
      gutter={8}
      toastOptions={{
        // Default options for all toasts
        duration: 4000,
        style: {
          background: 'hsl(var(--card))',
          color: 'hsl(var(--card-foreground))',
          border: '1px solid hsl(var(--border))',
          padding: '16px',
          borderRadius: '8px',
          fontSize: '14px',
          maxWidth: '500px',
        },
        // Success toast styles
        success: {
          duration: 3000,
          style: {
            background: 'hsl(var(--card))',
            border: '1px solid #10b981',
          },
          iconTheme: {
            primary: '#10b981',
            secondary: 'hsl(var(--card))',
          },
        },
        // Error toast styles
        error: {
          duration: 5000,
          style: {
            background: 'hsl(var(--card))',
            border: '1px solid #ef4444',
          },
          iconTheme: {
            primary: '#ef4444',
            secondary: 'hsl(var(--card))',
          },
        },
        // Loading toast styles
        loading: {
          style: {
            background: 'hsl(var(--card))',
            border: '1px solid #3b82f6',
          },
          iconTheme: {
            primary: '#3b82f6',
            secondary: 'hsl(var(--card))',
          },
        },
      }}
    />
  )
}
