import type { Metadata } from 'next';
import { requireMe } from '@/lib/api';
import styles from '../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Forwarding · Cull' } };

export default async function SetupPage() {
  const me = await requireMe('/setup');
  const addr = me.account.forwarding_address;
  return (
    <>
      <p className="kick">Forwarding</p>
      <h1 className={styles.title}>Send new inquiries to Cull</h1>
      <p className={styles.sub}>One forwarding rule in your email sends each new lead email from The Knot and WeddingWire here. Cull checks it and emails you the result within a few minutes. Your other email is never forwarded, and nothing is ever sent to a couple.</p>

      <div className={styles.fact}>
        <span className="lbl">Your forwarding address</span>
        <span className={styles.addr}>{addr}</span>
        <p className={styles.note}>Only you use it. Anything sent here is checked and the result comes back to you.</p>
      </div>
      {me.forwarding.gmail_code && (
        <div className={styles.fact}>
          <span className="lbl">Gmail confirmation code</span>
          <span className={styles.addr}>{me.forwarding.gmail_code}</span>
          <p className={styles.note}>Gmail sent this to your Cull address. Type it in at step 2 below.</p>
        </div>
      )}

      <div className={styles.cols}>
        <section className={styles.panel} aria-labelledby="gmail-h">
          <p className="kick" style={{ marginBottom: 6 }}><span style={{ color: 'var(--mark)' }}>1A</span> &nbsp;Gmail</p>
          <h2 id="gmail-h">If you use Gmail</h2>
          <ol className={styles.steps}>
            <li>Open Settings (the gear), then <b>See all settings</b>, then <b>Forwarding and POP/IMAP</b>.</li>
            <li>Choose <b>Add a forwarding address</b> and paste <span className={styles.code}>{addr}</span>. Gmail sends a confirmation code to that address. Cull emails the code straight back to you and shows it on this page and your contact sheet. Type it into Gmail and press <b>Verify</b>. Leave forwarding itself switched off: the filter in the next steps does the work.</li>
            <li>In the Gmail search box, search for <span className={styles.code}>from:(theknot.com OR weddingwire.com)</span>, open the search options and choose <b>Create filter</b>.</li>
            <li>Tick <b>Forward it to</b>, pick your Cull address and press <b>Create filter</b>. Add your website form&apos;s sender to the search if you want those checked too.</li>
          </ol>
        </section>
        <section className={styles.panel} aria-labelledby="outlook-h">
          <p className="kick" style={{ marginBottom: 6 }}><span style={{ color: 'var(--mark)' }}>2A</span> &nbsp;Outlook</p>
          <h2 id="outlook-h">If you use Outlook</h2>
          <ol className={styles.steps}>
            <li>Open Settings, then <b>Mail</b>, then <b>Rules</b>, and choose <b>Add new rule</b>. Name it Cull.</li>
            <li>Add the condition <b>From</b> and enter the sender address shown on one of your lead emails from The Knot. Add WeddingWire&apos;s sender the same way.</li>
            <li>Add the action <b>Forward to</b>, paste <span className={styles.code}>{addr}</span> and save. Outlook doesn&apos;t ask for a confirmation code.</li>
          </ol>
          <p className={styles.note}>If Outlook says forwarding to outside addresses isn&apos;t allowed, your email provider has switched it off. Email me and I&apos;ll set you up another way.</p>
        </section>
      </div>

      <div className={styles.panel}>
        <h2>Check it works</h2>
        <p>Forward one recent inquiry to your Cull address by hand. Within a few minutes it&apos;s on your <a href="/dashboard">contact sheet</a> and in your inbox. Forwarding a few at once by hand works too.</p>
        <p>{me.forwarding.inquiries_total > 0 ? 'It’s working: ' + me.forwarding.inquiries_total + ' inquiries have arrived so far.' : 'Nothing has arrived yet.'}</p>
      </div>
    </>
  );
}
