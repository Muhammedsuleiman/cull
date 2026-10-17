import type { Metadata, Viewport } from 'next';
import { Archivo, DM_Mono, Permanent_Marker } from 'next/font/google';
import { SITE_URL } from '@/lib/config';
import './globals.css';

// DESIGN.md section 3. Archivo is variable on weight and width (font-stretch 62% to 125%).
// adjustFontFallback is off so a missing glyph (○ ✕ in the legend) falls back through the spec's own stacks.
const archivo = Archivo({ subsets: ['latin', 'latin-ext'], axes: ['wdth'], display: 'swap', variable: '--font-archivo', adjustFontFallback: false });
const dmMono = DM_Mono({ subsets: ['latin', 'latin-ext'], weight: ['400', '500'], display: 'swap', variable: '--font-dm-mono', adjustFontFallback: false });
// Margin notes on the hero sheet only, always aria-hidden.
const marker = Permanent_Marker({ subsets: ['latin'], weight: '400', display: 'swap', variable: '--font-marker', adjustFontFallback: false });

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  applicationName: 'Cull',
};

export const viewport: Viewport = {
  colorScheme: 'light dark',
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#F3EFE6' },
    { media: '(prefers-color-scheme: dark)', color: '#11100E' },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={`${archivo.variable} ${dmMono.variable} ${marker.variable}`}>
      <body>{children}</body>
    </html>
  );
}
