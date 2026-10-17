/* Same-origin proxy from the browser to the Cull API, so the session cookie is first-party and the app pages'
   Content-Security-Policy can stay at connect-src 'self'. /api/x on this site is API_ORIGIN/cull/api/x. */
import type { NextRequest } from 'next/server';
import { API_ORIGIN, API_PREFIX } from '@/lib/api';

export const dynamic = 'force-dynamic';

const PASS_REQUEST = ['cookie', 'content-type', 'user-agent'];
const PASS_RESPONSE = ['content-type', 'set-cookie', 'location', 'cache-control'];

async function proxy(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }): Promise<Response> {
  const { path } = await ctx.params;
  if (path.some((p) => p === '..' || p === '.')) return new Response('Bad path', { status: 400 });
  const url = API_ORIGIN + API_PREFIX + '/api/' + path.map(encodeURIComponent).join('/') + req.nextUrl.search;
  const headers = new Headers();
  for (const h of PASS_REQUEST) {
    const v = req.headers.get(h);
    if (v) headers.set(h, v);
  }
  const fwd = req.headers.get('x-forwarded-for');
  if (fwd) headers.set('x-forwarded-for', fwd);
  let upstream: Response;
  try {
    upstream = await fetch(url, {
      method: req.method,
      headers,
      body: req.method === 'GET' || req.method === 'HEAD' ? undefined : await req.arrayBuffer(),
      redirect: 'manual',
      cache: 'no-store',
    });
  } catch {
    return Response.json({ detail: 'api_unreachable' }, { status: 503 });
  }
  const out = new Headers();
  for (const h of PASS_RESPONSE) {
    if (h === 'set-cookie') {
      for (const c of upstream.headers.getSetCookie()) out.append('set-cookie', c);
    } else {
      const v = upstream.headers.get(h);
      if (v) out.set(h, v);
    }
  }
  return new Response(upstream.body, { status: upstream.status, headers: out });
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE };
