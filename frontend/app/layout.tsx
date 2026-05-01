import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import { Providers } from './providers'
import { SafetyBar } from '@/components/safety/SafetyBar'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'ALH Medical - Light Therapy & Vital Monitoring',
  description: 'Clinical-grade medical web application for light therapy and vital monitoring',
  keywords: 'medical, light therapy, vital monitoring, healthcare, clinical',
  authors: [{ name: 'ALH Medical Team' }],
  robots: 'noindex, nofollow', // Privacy-first for medical app
  viewport: 'width=device-width, initial-scale=1, maximum-scale=1',
  themeColor: '#0066cc',
  manifest: '/manifest.json',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta name="format-detection" content="telephone=no" />
        <meta name="msapplication-TileColor" content="#0066cc" />
        <meta name="theme-color" content="#0066cc" />
        <link rel="icon" href="/favicon.ico" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
      </head>
      <body className={inter.className}>
        <Providers>
          <SafetyBar />
          <main className="pt-16">
            {children}
          </main>
        </Providers>
      </body>
    </html>
  )
}