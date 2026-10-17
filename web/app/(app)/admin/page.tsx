import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { apiGet, requireMe } from '@/lib/api';
import { AdminAction } from '../_components/client';
import styles from '../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Admin · Cull' } };

interface Overview {
  accounts: Array<{
    id: string; email: string; business_name: string; plan: string; status: string; forwarding_address: string;
    created_at: string; paid_since: string | null; in_refund_window: boolean; cancel_at_period_end: boolean;
    purge_after: string | null; this_month: { real: number; unclear: number; fake: number }; last_inquiry_at: string | null;
    stripe_customer_id: string | null;
  }>;
  queue: Array<{ type: string; id: string; account_id: string | null; frame?: number; label?: string; created_at: string; why: string; subject?: string | null; recipient?: string }>;
  events: Array<{ at: string; kind: string; level: string; account_id: string | null; data: Record<string, unknown> }>;
  founding: { taken: number; left: number };
  llm_24h: { calls: number; failed: number; input_tokens: number; output_tokens: number; avg_latency_ms: number };
  emails_24h: { sent: number; failed: number };
  last_retention: { ran_at: string; inquiries: number; inbound: number; fingerprints: number; accounts_purged: number } | null;
}

const when = (s: string | null) => (s ? s.replace('T', ' ').slice(0, 16) : '');

export default async function AdminPage() {
  const me = await requireMe('/admin');
  if (!me.user.is_admin) notFound();
  const o = (await apiGet<Overview>('/api/admin/overview')).data;
  if (!o) throw new Error('Could not load the admin overview.');
  const emailOf = Object.fromEntries(o.accounts.map((a) => [a.id, a.email]));
  return (
    <>
      <p className="kick">Admin</p>
      <h1 className={styles.title}>Cull, all accounts</h1>
      <div className={styles.stats}>
        <div className={styles.stat}><b>{o.founding.taken}</b><span>founding members ({o.founding.left} left)</span></div>
        <div className={styles.stat}><b>{o.queue.length}</b><span>in the review queue</span></div>
        <div className={styles.stat}><b>{o.llm_24h.calls}</b><span>{'drafts, 24h (' + o.llm_24h.failed + ' failed)'}</span></div>
        <div className={styles.stat}><b>{o.llm_24h.avg_latency_ms + ' ms'}</b><span>{'avg draft time · ' + (o.llm_24h.input_tokens + o.llm_24h.output_tokens) + ' tokens'}</span></div>
        <div className={styles.stat}><b>{o.emails_24h.sent}</b><span>{'emails sent, 24h (' + o.emails_24h.failed + ' failed)'}</span></div>
        <div className={styles.stat}><b>{o.last_retention ? o.last_retention.inquiries + o.last_retention.inbound : 'none'}</b><span>{o.last_retention ? 'deleted at last retention run, ' + when(o.last_retention.ran_at) : 'retention has not run yet'}</span></div>
      </div>

      <h2 className={styles.h}>Review queue</h2>
      {o.queue.length === 0 ? <p className="muted">Nothing waiting.</p> : (
        <div className={styles.scroll} role="region" aria-label="Review queue" tabIndex={0}>
          <table className={styles.table}>
            <thead><tr><th>When</th><th>Account</th><th>What</th><th>Why</th><th><span className="sr">Action</span></th></tr></thead>
            <tbody>
              {o.queue.map((q) => (
                <tr key={q.type + q.id}>
                  <td>{when(q.created_at)}</td>
                  <td>{q.account_id ? emailOf[q.account_id] || q.account_id : (q.recipient || 'no account')}</td>
                  <td>{q.type === 'inquiry' ? 'Frame ' + q.frame + 'A, ' + (q.label || '').toLowerCase() : 'Inbound email' + (q.subject ? ': ' + q.subject : '')}</td>
                  <td>{q.why}</td>
                  <td><AdminAction path={q.type === 'inquiry' ? `admin/inquiries/${q.id}/retry` : `admin/inbound/${q.id}/retry`} label="Retry" /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h2 className={styles.h}>Accounts</h2>
      <div className={styles.scroll} role="region" aria-label="Accounts" tabIndex={0}>
        <table className={styles.table}>
          <thead><tr><th>Account</th><th>Status</th><th>This month</th><th>Last inquiry</th><th>Forwarding address</th><th><span className="sr">Action</span></th></tr></thead>
          <tbody>
            {o.accounts.map((a) => (
              <tr key={a.id}>
                <td><b>{a.business_name || '(no name yet)'}</b><br />{a.email}<br /><span className="muted">{'joined ' + when(a.created_at)}</span></td>
                <td>
                  <span className={styles.pill}>{a.status}</span>{a.cancel_at_period_end ? ' cancelling' : ''}
                  {a.in_refund_window && <><br /><span className="muted">in 30-day refund window</span></>}
                  {a.purge_after && <><br /><span className="muted">{'purge ' + when(a.purge_after)}</span></>}
                  {a.stripe_customer_id && <><br /><a href={'https://dashboard.stripe.com/customers/' + a.stripe_customer_id}>Stripe</a></>}
                </td>
                <td>{'○ ' + a.this_month.real + '  ? ' + a.this_month.unclear + '  ✕ ' + a.this_month.fake}</td>
                <td>{when(a.last_inquiry_at)}</td>
                <td><span className={styles.code}>{a.forwarding_address}</span></td>
                <td><AdminAction path={`admin/accounts/${a.id}/purge`} label="Delete data" confirm={'Delete every inquiry and raw email for ' + (a.email || a.id) + '? This cannot be undone.'} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className={styles.h}>Recent activity</h2>
      <div className={styles.scroll} role="region" aria-label="Recent activity" tabIndex={0}>
        <table className={styles.table}>
          <thead><tr><th>When</th><th>Event</th><th>Account</th><th>Details</th></tr></thead>
          <tbody>
            {o.events.map((e, i) => (
              <tr key={i}>
                <td>{when(e.at)}</td>
                <td>{(e.level !== 'info' ? e.level.toUpperCase() + ' ' : '') + e.kind}</td>
                <td>{e.account_id ? emailOf[e.account_id] || e.account_id.slice(0, 8) : ''}</td>
                <td><span className="muted">{Object.entries(e.data).filter(([k]) => !k.endsWith('_id')).map(([k, v]) => k + ': ' + JSON.stringify(v)).join(' · ')}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
