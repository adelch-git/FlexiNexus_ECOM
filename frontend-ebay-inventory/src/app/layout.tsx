import type { Metadata } from 'next'
import { Inter, JetBrains_Mono } from 'next/font/google'
import './globals.css'
import { Providers } from '@/components/providers'
import { Toaster } from '@/components/ui/toaster'

const inter = Inter({
  subsets: ['latin'],
  display: 'swap',
  variable: '--font-inter',
})

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  display: 'swap',
  variable: '--font-jetbrains-mono',
})

export const metadata: Metadata = {
  title: 'FlexiNexus eBay Inventory AI | Multi-Marketplace Recommendations',
  description: 'AI-powered product recommendations for eBay, Amazon, and Shopify. Get 91% confidence category suggestions in seconds.',
  keywords: [
    'eBay',
    'Amazon',
    'Shopify',
    'AI recommendations',
    'multi-marketplace',
    'product listing',
    'category mapping',
    'e-commerce automation',
  ],
  authors: [{ name: 'FlexiNexus' }],
  creator: 'FlexiNexus',
  publisher: 'FlexiNexus',
  robots: {
    index: true,
    follow: true,
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://ebay-inventory.flexinexus.com',
    title: 'FlexiNexus eBay Inventory AI',
    description: 'AI-powered multi-marketplace recommendations with 91% confidence',
    siteName: 'FlexiNexus eBay Inventory AI',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'FlexiNexus eBay Inventory AI',
    description: 'AI-powered multi-marketplace recommendations',
    creator: '@flexinexus',
  },
  viewport: {
    width: 'device-width',
    initialScale: 1,
    maximumScale: 1,
  },
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#ffffff' },
    { media: '(prefers-color-scheme: dark)', color: '#020617' },
  ],
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head />
      <body
        className={`${inter.variable} ${jetbrainsMono.variable} font-sans antialiased`}
      >
        <Providers>
          <div className="relative flex min-h-screen flex-col bg-background">
            {children}
          </div>
          <Toaster />
        </Providers>
      </body>
    </html>
  )
}
