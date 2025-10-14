import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Gift Genie - AI-Powered Gift Recommendations',
  description: 'Revolutionary AI platform for personalized gift discovery. Ultra-professional, lightning-fast, and built for scale.',
  keywords: ['AI', 'gift recommendations', 'personalized shopping', 'machine learning', 'e-commerce'],
  authors: [{ name: 'Gift Genie Team' }],
  creator: 'Gift Genie',
  publisher: 'Gift Genie',
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://giftgenie.ai',
    title: 'Gift Genie - AI-Powered Gift Recommendations',
    description: 'Revolutionary AI platform for personalized gift discovery',
    siteName: 'Gift Genie',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Gift Genie - AI-Powered Gift Recommendations',
    description: 'Revolutionary AI platform for personalized gift discovery',
    creator: '@giftgenie',
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <body className="min-h-screen bg-background font-sans antialiased">
        {children}
      </body>
    </html>
  );
}

