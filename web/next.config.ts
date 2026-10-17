import { fileURLToPath } from 'node:url';
import type { NextConfig } from 'next';
import { missingSettings } from './lib/config';

const isDev = process.env.NODE_ENV !== 'production';

// The static site's policy from site/vercel.json, adjusted only for what Next needs:
//  - script-src and style-src add 'self' for the /_next/static files (inline stays allowed, as before).
//  - fonts are self-hosted by next/font, so Google Fonts drops out of style-src and font-src becomes 'self'.
//  - connect-src stays 'none' and form-action stays 'none': the in-browser audit cannot send anything.
// Development alone adds 'unsafe-eval' and a websocket for hot reload.
const csp = [
  "default-src 'none'",
  "script-src 'self' 'unsafe-inline'" + (isDev ? " 'unsafe-eval'" : ''),
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self'",
  "img-src 'self' data:",
  isDev ? "connect-src 'self' ws: wss:" : "connect-src 'none'",
  "form-action 'none'",
  "base-uri 'none'",
  "frame-ancestors 'none'",
].join('; ');

// The member app (sign-in, contact sheet, settings, admin) talks to the API through the same-origin proxy in
// app/api/[...path], so its pages allow connect-src 'self'. Nothing else changes, and the marketing pages and
// the free audit keep connect-src 'none'.
const appCsp = csp
  .replace(isDev ? "connect-src 'self' ws: wss:" : "connect-src 'none'", isDev ? "connect-src 'self' ws: wss:" : "connect-src 'self'")
  .replace("form-action 'none'", "form-action 'self'");
const APP_ROUTES = ['/login/:path*', '/dashboard/:path*', '/settings/:path*', '/setup/:path*', '/admin/:path*'];

const securityHeaders = [
  { key: 'Content-Security-Policy', value: csp },
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
  { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=(), payment=(), usb=()' },
  { key: 'X-Frame-Options', value: 'DENY' },
];

if (!isDev) {
  const missing = missingSettings();
  if (missing.length) {
    console.warn('\n[cull] Not configured yet (see .env.example): ' + missing.join(', ') +
      '\n[cull] The pages build, but those spots show "not configured" and links stay plain text.\n');
  }
}

const nextConfig: NextConfig = {
  // web/ is the app root, inside the kit's git repo
  turbopack: { root: fileURLToPath(new URL('.', import.meta.url)) },
  poweredByHeader: false,
  reactStrictMode: true,
  async headers() {
    return [
      { source: '/:path*', headers: securityHeaders },
      // later entries win for the same header key
      ...APP_ROUTES.map((source) => ({ source, headers: [{ key: 'Content-Security-Policy', value: appCsp }, { key: 'Cache-Control', value: 'no-store' }] })),
      { source: '/og.png', headers: [{ key: 'Cache-Control', value: 'public, max-age=86400' }] },
    ];
  },
  async redirects() {
    return [
      { source: '/sample', destination: '/sample-audit', permanent: false },
      // old static-site URLs
      { source: '/sample-audit.html', destination: '/sample-audit', permanent: true },
      { source: '/index.html', destination: '/', permanent: true },
      // privacy and terms are sections of the landing page
      { source: '/privacy', destination: '/#privacy', permanent: false },
      { source: '/terms', destination: '/#terms', permanent: false },
    ];
  },
};

export default nextConfig;
