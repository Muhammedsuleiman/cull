/* Every value that was a {{PLACEHOLDER}} in the static site, read from the environment in one place.
   See .env.example. Pages are prerendered, so the values are read at build time.

   Only the Stripe link is NEXT_PUBLIC_, because the offer under an audit result is rendered in the browser. */

export interface Setting {
  /** The environment variable to set. */
  env: string;
  /** The trimmed value, or null when the variable is missing or blank. */
  value: string | null;
}

function setting(env: string, raw: string | undefined): Setting {
  const v = (raw || '').trim();
  return { env, value: v ? v : null };
}

// NEXT_PUBLIC_ values must be read with a literal process.env.NAME so Next can inline them in the browser bundle.
export const STRIPE_PAYMENT_LINK = setting('NEXT_PUBLIC_STRIPE_PAYMENT_LINK', process.env.NEXT_PUBLIC_STRIPE_PAYMENT_LINK);
export const AUDIT_EMAIL = setting('AUDIT_EMAIL', process.env.AUDIT_EMAIL);
export const CONTACT_EMAIL = setting('CONTACT_EMAIL', process.env.CONTACT_EMAIL);
export const BUSINESS_ADDRESS = setting('BUSINESS_ADDRESS', process.env.BUSINESS_ADDRESS);
export const LAUNCH_DATE = setting('LAUNCH_DATE', process.env.LAUNCH_DATE);

/** Canonical origin for metadata, canonical links and og:image. Defaults to the planned domain. */
export const SITE_URL = (process.env.SITE_URL || '').trim().replace(/\/+$/, '') || 'https://usecull.com';

/** True outside production builds, where a missing value is shown loudly. */
export const IS_DEV = process.env.NODE_ENV !== 'production';

/** Settings that are still missing, for the build-time warning in next.config.ts. */
export function missingSettings(): string[] {
  return [STRIPE_PAYMENT_LINK, AUDIT_EMAIL, CONTACT_EMAIL, BUSINESS_ADDRESS, LAUNCH_DATE]
    .filter((s) => s.value === null)
    .map((s) => s.env);
}
