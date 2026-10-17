import { MailLink } from '@/components/Setting';
import { CONTACT_EMAIL } from '@/lib/config';
import styles from './Legal.module.css';

export function Legal() {
  return (
    <section className="sec" id="legal" aria-label="Privacy and terms">
      <div className={'wrap ' + styles.legal}>
        <div id="privacy">
          <p className="kick">Privacy</p>
          <h2 className="h2" style={{ fontSize: 'clamp(26px,2.8vw,34px)' }}>What happens to the inquiries</h2>
          <p className="muted">The inquiries you check contain other people&apos;s details, so here is exactly what happens to them.</p>
          <ul>
            <li><b>The free audit on this page:</b> runs in your browser. Nothing you paste or upload is sent to me or stored anywhere.</li>
            <li><b>What I collect for hand audits and members:</b> the inquiries you forward, what you tell me about your business and spend, and your email address. Founding members&apos; payments are handled by Stripe. I never see your card number.</li>
            <li><b>What I use it for:</b> producing your report and reply drafts, and nothing else. I don&apos;t sell or share it, and I don&apos;t use it to contact the couples.</li>
            <li><b>Duplicate checks across vendors:</b> to spot the same message sent to many vendors under different names, I keep a fingerprint of each forwarded message&apos;s wording and of its sender&apos;s address (one-way hashes, keyed with a secret). A couple sending the same note to several vendors isn&apos;t counted against them. The fingerprint can&apos;t be turned back into the message and holds no readable names, emails or phone numbers.</li>
            <li><b>Who processes it:</b> Postmark (receiving your forwarded emails and sending you the results), Render (hosting), Stripe (payments) and Anthropic, whose Claude model writes the reply drafts. Anthropic receives the inquiry and your business details, never your payment details, and its commercial terms don&apos;t allow it to train on them.</li>
            <li><b>Where it&apos;s stored:</b> Cull&apos;s database is in the EU, in Frankfurt, Germany. Postmark and Anthropic handle the email and the drafts in the US on their way through.</li>
            <li><b>How long I keep it:</b> hand-audit inquiries are deleted 30 days after your report is sent. Members&apos; inquiries, and the emails they came in, are deleted 90 days after they arrive, or within 7 days of your membership ending. Message fingerprints are deleted after 180 days.</li>
            <li><b>Your rights:</b> email <MailLink s={CONTACT_EMAIL} /> to see, correct or delete anything I hold about you, and I&apos;ll do it within 7 days. California residents have the rights set out in the CCPA, and I&apos;ll honour them.</li>
            <li><b>This website:</b> it uses no ad pixels and no third-party analytics, and the public pages set no cookies. If you sign in as a member, one cookie keeps you signed in. Its fonts are served from this site, so no font service sees your visit.</li>
          </ul>
        </div>
        <div id="terms">
          <p className="kick">Terms</p>
          <h2 className="h2" style={{ fontSize: 'clamp(26px,2.8vw,34px)' }}>The short version</h2>
          <ul>
            <li><b>The service:</b> Cull scores wedding inquiries using the published rules above and drafts first replies. It never sends anything to a couple. Scores are opinions based on warning signs. They are not statements of fact about any person and you shouldn&apos;t present them as such.</li>
            <li><b>Your part:</b> only check inquiries you received for your own business. You decide what to reply to, what to send and what to tell any platform.</li>
            <li><b>Billing:</b> the founding plan is $39 a month, charged monthly through Stripe until you cancel. Cancel from your account settings or by emailing <MailLink s={CONTACT_EMAIL} />, and no further charges are made.</li>
            <li><b>Refunds:</b> full refund on request within your first 30 days.</li>
            <li><b>No guarantee of results:</b> I can&apos;t promise more bookings, platform credits or any particular outcome.</li>
            <li><b>Liability:</b> to the extent the law allows, my total liability is limited to what you paid in the 3 months before a claim.</li>
            <li><b>Changes:</b> if these terms change, members get 30 days&apos; notice by email.</li>
          </ul>
        </div>
      </div>
    </section>
  );
}
