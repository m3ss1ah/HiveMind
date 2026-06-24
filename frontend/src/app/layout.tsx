import type { Metadata } from 'next'
import { Outfit, Inter, JetBrains_Mono } from 'next/font/google'
import './globals.css'

const outfit = Outfit({ 
  subsets: ['latin'],
  variable: '--font-display'
})

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-body'
})

const jetbrainsMono = JetBrains_Mono({
  weight: ['400', '500', '700'],
  subsets: ['latin'],
  variable: '--font-data'
})

export const metadata: Metadata = {
  title: 'HIVE-MIND | Intelligence',
  description: 'Autonomous Financial Intelligence Platform',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className={`${outfit.variable} ${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="font-body text-[#94A3B8] bg-[#020617] antialiased m-0 p-0 h-screen w-full overflow-hidden flex flex-col">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-[#1E293B] via-[#020617] to-[#020617] -z-10 opacity-60"></div>
        {children}
      </body>
    </html>
  )
}
