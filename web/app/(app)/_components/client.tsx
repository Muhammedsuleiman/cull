'use client';
/* The member app's interactive pieces. Each talks to the Cull API through the same-origin proxy (/api/...),
   always with a JSON body (the API refuses cookie-authenticated writes that aren't JSON). */
import { useRouter } from 'next/navigation';
import { useState, type FormEvent } from 'react';
import styles from '../app.module.css';

const ERRORS: Record<string, string> = {
  invalid_email: 'That email address doesn’t look right.',
  rate_limited: 'Too many tries. Wait a few minutes and try again.',
  link_expired: 'This link has expired or was already used. Ask for a new one below.',
  founding_full: 'The twenty founding places are taken.',
  already_member: 'You’re already a member.',
  billing_not_configured: 'Payments aren’t switched on yet. Email me and I’ll sort it out.',
  no_billing_account: 'There’s no billing account yet.',
  invalid_notify_email: 'The email for results doesn’t look right.',
  api_unreachable: 'Cull can’t be reached right now. Try again in a minute.',
};

async function call(method: string, path: string, body?: unknown): Promise<{ ok: boolean; data: Record<string, unknown> }> {
  try {
    const r = await fetch('/api/' + path, {
      method,
      headers: { 'content-type': 'application/json' },
      body: method === 'GET' ? undefined : JSON.stringify(body ?? {}),
    });
    const data = (await r.json().catch(() => ({}))) as Record<string, unknown>;
    return { ok: r.ok, data };
  } catch {
    return { ok: false, data: { detail: 'api_unreachable' } };
  }
}

function errorText(data: Record<string, unknown>): string {
  const d = data.detail;
  if (typeof d === 'string' && ERRORS[d]) return ERRORS[d];
  return 'Something went wrong. Try again, or email me if it keeps happening.';
}

export function LoginForm({ next, cta }: { next: string; cta: string }) {
  const [email, setEmail] = useState('');
  const [state, setState] = useState<'idle' | 'busy' | 'sent'>('idle');
  const [err, setErr] = useState('');
  async function submit(e: FormEvent) {
    e.preventDefault();
    setState('busy');
    setErr('');
    const r = await call('POST', 'auth/magic-link', { email, next });
    if (r.ok) setState('sent');
    else {
      setState('idle');
      setErr(errorText(r.data));
    }
  }
  if (state === 'sent') {
    return (
      <div className={styles.fact} role="status">
        <span className="lbl">Check your email</span>
        <p style={{ margin: 0 }}>I&apos;ve sent a sign-in link to <b>{email}</b>. It works once, for the next 30 minutes. If it hasn&apos;t arrived in a couple of minutes, check spam, or <button type="button" className="linkbtn" onClick={() => setState('idle')}>try again</button>.</p>
      </div>
    );
  }
  return (
    <form onSubmit={submit} noValidate>
      <div className="field">
        <label htmlFor="email">Your business email</label>
        <input id="email" className="input" type="email" autoComplete="email" required value={email}
          onChange={(e) => setEmail(e.target.value)} aria-describedby="email-hint" />
        <p className="hint" id="email-hint">No password. I&apos;ll email you a link that signs you in.</p>
      </div>
      <button className="btn" type="submit" disabled={state === 'busy'}>{state === 'busy' ? 'Sending' : cta}</button>
      <p className={styles.status + (err ? ' ' + styles.err : '')} role="alert">{err}</p>
    </form>
  );
}

export function VerifyButton({ token }: { token: string }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  async function go() {
    setBusy(true);
    const r = await call('POST', 'auth/verify', { token });
    if (r.ok) {
      window.location.assign(typeof r.data.next === 'string' ? r.data.next : '/dashboard');
      return;
    }
    setBusy(false);
    setErr(errorText(r.data));
  }
  return (
    <div>
      <button className="btn" type="button" onClick={go} disabled={busy || !token}>{busy ? 'Signing in' : 'Sign in to Cull'}</button>
      <p className={styles.status + (err ? ' ' + styles.err : '')} role="alert">{err}{err ? <> <a href="/login">Get a new link</a>.</> : null}</p>
    </div>
  );
}

export function SignOutButton() {
  const router = useRouter();
  async function go() {
    await call('POST', 'auth/logout');
    router.push('/');
    router.refresh();
  }
  return <button type="button" className="linkbtn" onClick={go} style={{ padding: '10px 0', minHeight: 0 }}>Sign out</button>;
}

export function CheckoutButton({ label }: { label: string }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  async function go() {
    setBusy(true);
    setErr('');
    const r = await call('POST', 'billing/checkout');
    if (r.ok && typeof r.data.url === 'string') {
      window.location.assign(r.data.url);
      return;
    }
    setBusy(false);
    setErr(errorText(r.data));
  }
  return (
    <div>
      <button className="btn" type="button" onClick={go} disabled={busy}>{busy ? 'Opening Stripe' : label}</button>
      <p className={styles.status + (err ? ' ' + styles.err : '')} role="alert">{err}</p>
    </div>
  );
}

export function PortalButton() {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  async function go() {
    setBusy(true);
    const r = await call('POST', 'billing/portal');
    if (r.ok && typeof r.data.url === 'string') {
      window.location.assign(r.data.url);
      return;
    }
    setBusy(false);
    setErr(errorText(r.data));
  }
  return (
    <div>
      <button className="btn ghost" type="button" onClick={go} disabled={busy}>{busy ? 'Opening Stripe' : 'Billing, card and cancelling'}</button>
      <p className={styles.status + (err ? ' ' + styles.err : '')} role="alert">{err}</p>
    </div>
  );
}

export function SpendForm({ platforms, spend }: { platforms: string[]; spend: Record<string, number> }) {
  const router = useRouter();
  const [vals, setVals] = useState<Record<string, string>>(
    Object.fromEntries(platforms.map((p) => [p, spend[p] !== undefined ? String(spend[p]) : ''])));
  const [msg, setMsg] = useState('');
  async function save(e: FormEvent) {
    e.preventDefault();
    const out: Record<string, string> = {};
    for (const [k, v] of Object.entries(vals)) if (v.trim()) out[k] = v.replace(/[$,\s]/g, '');
    setMsg('Saving');
    const r = await call('PUT', 'spend', { spend: out });
    setMsg(r.ok ? 'Saved. The numbers above use it.' : errorText(r.data));
    if (r.ok) router.refresh();
  }
  return (
    <form onSubmit={save} id="spend" aria-labelledby="spend-h">
      <p className="lbl" id="spend-h">What you pay each platform a month</p>
      <div className={styles.spend}>
        {platforms.map((p) => (
          <div className="field" key={p}>
            <label htmlFor={'sp-' + p}>{p}</label>
            <input id={'sp-' + p} className="input" inputMode="decimal" placeholder="$0" value={vals[p] ?? ''}
              onChange={(e) => setVals({ ...vals, [p]: e.target.value })} />
          </div>
        ))}
        <button className="btn ghost" type="submit">Save spend</button>
      </div>
      <p className={styles.status} role="status">{msg}</p>
    </form>
  );
}

export function CopyDraft({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setDone(true);
      setTimeout(() => setDone(false), 2000);
    } catch {
      setDone(false);
    }
  }
  return <button type="button" className={styles.copy} onClick={copy}>{done ? 'Copied' : 'Copy draft'}</button>;
}

export interface SettingsValues {
  business_name: string; vendor_first_name: string; category: string; states: string; tone: string;
  packages: string; sample_replies: string; signoff: string; notify_email: string;
}

export function SettingsForm({ initial, loginEmail }: { initial: SettingsValues; loginEmail: string }) {
  const [v, setV] = useState<SettingsValues>(initial);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState(false);
  const set = (k: keyof SettingsValues) => (e: { target: { value: string } }) => setV({ ...v, [k]: e.target.value });
  async function save(e: FormEvent) {
    e.preventDefault();
    setMsg('Saving');
    const r = await call('PUT', 'settings', v);
    setErr(!r.ok);
    setMsg(r.ok ? 'Saved. New drafts use these, and your inquiries were re-checked with your name, category and states.' : errorText(r.data));
  }
  return (
    <form onSubmit={save} className={styles.form}>
      <div className="field">
        <label htmlFor="bn">Business name</label>
        <input id="bn" className="input" value={v.business_name} onChange={set('business_name')} />
      </div>
      <div className="field">
        <label htmlFor="fn">Your first name</label>
        <input id="fn" className="input" value={v.vendor_first_name} onChange={set('vendor_first_name')} aria-describedby="fn-h" />
        <p className="hint" id="fn-h">The name couples use. An inquiry that uses it counts as more likely real.</p>
      </div>
      <div className="field">
        <label htmlFor="cat">What you do</label>
        <select id="cat" className="select" value={v.category} onChange={set('category')}>
          <option value="photographer">Photographer</option>
          <option value="venue">Venue</option>
          <option value="dj">DJ</option>
          <option value="planner">Planner</option>
        </select>
      </div>
      <div className="field">
        <label htmlFor="st">States you serve</label>
        <input id="st" className="input" value={v.states} onChange={set('states')} placeholder="OH, KY" aria-describedby="st-h" />
        <p className="hint" id="st-h">Two-letter codes. Weddings outside them count as a light warning sign.</p>
      </div>
      <div className="field full">
        <label htmlFor="tone">Tone of your replies</label>
        <select id="tone" className="select" value={v.tone} onChange={set('tone')} style={{ maxWidth: 420 }}>
          <option value="warm">Warm and personal</option>
          <option value="relaxed">Relaxed and friendly</option>
          <option value="polished">Polished and professional</option>
        </select>
      </div>
      <div className="field full">
        <label htmlFor="pk">Your packages and pricing</label>
        <textarea id="pk" className="input" value={v.packages} onChange={set('packages')} aria-describedby="pk-h" />
        <p className="hint" id="pk-h">Paste your pricing guide or a summary. Drafts only quote what&apos;s here and leave [brackets] for anything else.</p>
      </div>
      <div className="field full">
        <label htmlFor="sr">Two or three first replies you were happy with</label>
        <textarea id="sr" className="input" value={v.sample_replies} onChange={set('sample_replies')} aria-describedby="sr-h" style={{ minHeight: 200 }} />
        <p className="hint" id="sr-h">Paste them as you sent them. The drafts copy your way of writing, not the details.</p>
      </div>
      <div className="field">
        <label htmlFor="so">Sign-off</label>
        <input id="so" className="input" value={v.signoff} onChange={set('signoff')} placeholder="Talk soon, Dana" />
      </div>
      <div className="field">
        <label htmlFor="ne">Send results to</label>
        <input id="ne" className="input" type="email" value={v.notify_email} onChange={set('notify_email')} placeholder={loginEmail} aria-describedby="ne-h" />
        <p className="hint" id="ne-h">Leave blank to use {loginEmail}.</p>
      </div>
      <div className="full">
        <button className="btn" type="submit">Save settings</button>
        <p className={styles.status + (err ? ' ' + styles.err : '')} role="status">{msg}</p>
      </div>
    </form>
  );
}

export function AdminAction({ path, label, confirm }: { path: string; label: string; confirm?: string }) {
  const router = useRouter();
  const [msg, setMsg] = useState('');
  async function go() {
    if (confirm && !window.confirm(confirm)) return;
    setMsg('…');
    const r = await call('POST', path);
    setMsg(r.ok ? 'Done' : errorText(r.data));
    router.refresh();
  }
  return (
    <span className={styles.row}>
      <button type="button" className={styles.copy} onClick={go}>{label}</button>
      <span className={styles.status} role="status" style={{ margin: 0 }}>{msg}</span>
    </span>
  );
}
