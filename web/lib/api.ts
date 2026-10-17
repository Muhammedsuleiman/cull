/* Server-side access to the Cull API (the member app's data). Server components call it with the visitor's
   session cookie; the browser reaches the same API through the same-origin proxy in app/api/[...path]. */
import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

/** Where the API runs. Server-only: the browser never talks to it directly. */
export const API_ORIGIN = (process.env.API_ORIGIN || 'http://localhost:8000').replace(/\/+$/, '');
/** Every Cull route sits under this prefix on the shared host. */
export const API_PREFIX = '/cull';
export const SESSION_COOKIE = 'cull_session';

export async function apiGet<T>(path: string): Promise<{ status: number; data: T | null }> {
  const jar = await cookies();
  const s = jar.get(SESSION_COOKIE);
  let r: Response;
  try {
    r = await fetch(API_ORIGIN + API_PREFIX + path, {
      headers: s ? { cookie: `${SESSION_COOKIE}=${s.value}` } : {},
      cache: 'no-store',
    });
  } catch {
    return { status: 503, data: null };
  }
  if (!r.ok) return { status: r.status, data: null };
  return { status: r.status, data: (await r.json()) as T };
}

export interface Me {
  user: { email: string; is_admin: boolean };
  account: {
    id: string; business_name: string; vendor_first_name: string; category: string; states: string; tone: string;
    packages: string; sample_replies: string; signoff: string; notify_email: string; spend: Record<string, number>;
    forwarding_address: string;
  };
  billing: {
    plan: string; status: string; entitled: boolean; has_customer: boolean; paid_since: string | null;
    refund_window_until: string | null; current_period_end: string | null; cancel_at_period_end: boolean;
    seats_left: number; cap: number;
  };
  forwarding: { gmail_code: string | null; gmail_link: string | null; gmail_code_at: string | null; inquiries_total: number };
  retention_days: number;
}

/** The signed-in member, or a redirect to the sign-in page. */
export async function requireMe(next: string): Promise<Me> {
  const r = await apiGet<Me>('/api/me');
  if (r.status === 401 || r.status === 403) redirect('/login?next=' + encodeURIComponent(next));
  if (!r.data) throw new Error('The Cull API is not reachable (API_ORIGIN=' + API_ORIGIN + ').');
  return r.data;
}
