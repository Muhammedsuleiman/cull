import { MailLink, SettingText } from '@/components/Setting';
import { CONTACT_EMAIL, LAUNCH_DATE } from '@/lib/config';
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
            <li><b>Duplicate checks across vendors:</b> to spot the same message sent to many vendors, I keep a fingerprint of each forwarded message&apos;s wording (a one-way hash of short word sequences). It can&apos;t be turned back into the message and contains no names, emails or phone numbers.</li>
            <li><b>Who processes it:</b> my email provider, my hosting provider and Stripe. Reply drafts may be written with the help of an AI language model provider, which receives the inquiry text but not your payment details, under terms that don&apos;t allow it to train on your data.</li>
            <li><b>How long I keep it:</b> hand-audit inquiries are deleted 30 days after your report is sent. Members&apos; inquiries are deleted 90 days after they arrive, or within 7 days of you cancelling.</li>
            <li><b>Your rights:</b> email <MailLink s={CONTACT_EMAIL} /> to see, correct or delete anything I hold about you, and I&apos;ll do it within 7 days. California residents have the rights set out in the CCPA, and I&apos;ll honour them.</li>
            <li><b>This website:</b> it uses no cookies, no ad pixels and no third-party analytics. Its fonts are served from this site, so no font service sees your visit.</li>
          </ul>
        </div>
        <div id="terms">
          <p className="kick">Terms</p>
          <h2 className="h2" style={{ fontSize: 'clamp(26px,2.8vw,34px)' }}>The short version</h2>
          <ul>
            <li><b>The service:</b> Cull scores wedding inquiries using the published rules above and drafts first replies. Scores are opinions based on warning signs. They are not statements of fact about any person and you shouldn&apos;t present them as such.</li>
            <li><b>Your part:</b> only check inquiries you received for your own business. You decide what to reply to, what to send and what to tell any platform.</li>
            <li><b>Billing:</b> the founding plan is $39 a month, charged monthly through Stripe until you cancel. Cancel by emailing <MailLink s={CONTACT_EMAIL} />, and no further charges are made.</li>
            <li><b>Refunds:</b> full refund on request within your first 30 days, and a full refund of all payments for every founding member if the automatic version isn&apos;t live by <SettingText s={LAUNCH_DATE} />.</li>
            <li><b>No guarantee of results:</b> I can&apos;t promise more bookings, platform credits or any particular outcome.</li>
            <li><b>Liability:</b> to the extent the law allows, my total liability is limited to what you paid in the 3 months before a claim.</li>
            <li><b>Changes:</b> if these terms change, members get 30 days&apos; notice by email.</li>
          </ul>
        </div>
      </div>
    </section>
  );
}
