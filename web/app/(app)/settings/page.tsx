import type { Metadata } from 'next';
import { requireMe } from '@/lib/api';
import { PortalButton, SettingsForm } from '../_components/client';
import styles from '../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Settings · Cull' } };

const day = (s: string | null) => (s ? new Date(s + 'Z').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' }) : '');

export default async function SettingsPage() {
  const me = await requireMe('/settings');
  const a = me.account;
  const b = me.billing;
  const status = b.entitled
    ? (b.cancel_at_period_end ? 'Founding member until ' + day(b.current_period_end) + ', then cancelled.' : 'Founding member, $39 a month' + (b.current_period_end ? ', renews ' + day(b.current_period_end) : '') + '.')
    : b.status === 'canceled' ? 'Your membership has ended.' : 'Not a member yet.';
  return (
    <>
      <p className="kick">Settings</p>
      <h1 className={styles.title}>Your business and your voice</h1>
      <p className={styles.sub}>The reply drafts are written from these, in your tone, and signed with your sign-off. Your name, category and states also feed the published scoring rules.</p>
      <SettingsForm loginEmail={me.user.email} initial={{
        business_name: a.business_name, vendor_first_name: a.vendor_first_name, category: a.category, states: a.states,
        tone: a.tone, packages: a.packages, sample_replies: a.sample_replies, signoff: a.signoff, notify_email: a.notify_email,
      }} />

      <h2 className={styles.h} id="billing">Billing</h2>
      <div className={styles.panel}>
        <p><b>{status}</b></p>
        {b.entitled && b.refund_window_until && new Date(b.refund_window_until + 'Z') > new Date() && (
          <p>{'Your 30-day refund guarantee runs until ' + day(b.refund_window_until) + '. Email me if it isn’t worth it.'}</p>
        )}
        {b.has_customer
          ? <><p>Change your card, see invoices or cancel on Stripe&apos;s billing page. Cancelling stops future charges; your inquiries are deleted within 7 days of your membership ending.</p><PortalButton /></>
          : <p><a href="/dashboard">Become a founding member</a></p>}
      </div>

      <h2 className={styles.h}>Your data</h2>
      <div className={styles.panel}>
        <p>{'Inquiries and the emails they came in are deleted ' + me.retention_days + ' days after they arrive. To see or delete everything sooner, email me and it’s done within 7 days.'}</p>
        <p>Signed in as {me.user.email}.</p>
      </div>
    </>
  );
}
