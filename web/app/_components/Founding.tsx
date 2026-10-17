import { JOIN_HREF } from '@/lib/config';
import styles from './Founding.module.css';

export function Founding() {
  return (
    <section className="sec" id="founding" aria-labelledby="founding-h">
      <div className="wrap">
        <p className="kick">Founding members</p>
        <h2 className="h2" id="founding-h">Every new inquiry checked as it arrives</h2>
        <p className="lede">The audit shows you one month. Founding members get the same check on every new inquiry, as it arrives, plus a first reply ready to send to the real ones.</p>
        <div className={styles.env}>
          <div className={styles.envcard}>
            <div className={styles.flap}><span>Founding member</span><span>20 places</span></div>
            <div className={styles.body}>
              <div className={styles.price}><b>$39</b><span>a month · every platform</span></div>
              <ul className={styles.tick}>
                <li><i aria-hidden="true"></i><span>Your own forwarding address. Set one forwarding rule in Gmail or Outlook so new lead emails from The Knot, WeddingWire, Zola and your website form go to it. The steps are in your account.</span></li>
                <li><i aria-hidden="true"></i><span>Every forwarded inquiry scored with the reasons, and the real ones sent back with a short, personal first reply drafted from your packages and your way of writing.</span></li>
                <li><i aria-hidden="true"></i><span>Nothing is sent to a couple without your say-so. You copy the draft, edit it and send it yourself.</span></li>
                <li><i aria-hidden="true"></i><span>A monthly report of real, unclear and likely fake per platform, and your cost per real lead, ready for contract renewal or when you ask a platform for credit.</span></li>
              </ul>
              <a className="btn" href={JOIN_HREF}>Become a founding member</a>
              <p className={styles.smallprint}>You sign in with your email, then pay by card through Stripe. You can run the free audit first and decide afterwards.</p>
            </div>
          </div>
          <div className={styles.terms}>
            <p><b>How it works.</b> Each forwarded inquiry is checked as it arrives, any time of day, and comes back to you by email within a few minutes, with the reasons and, for the real ones, a first reply to edit. Every inquiry also lands on your contact sheet, with your cost per real lead for the month.</p>
            <p><b>$39 a month, covering every platform you use.</b> That price stays for as long as you stay a member. The planned price after the founding period is $79 a month for more than one platform.</p>
            <p><b>Month to month.</b> No contract. Cancel any time from your account settings, or by email.</p>
            <p><b>Refund guarantee.</b> If in your first 30 days you don&apos;t think it was worth $39, email me and I&apos;ll refund the full amount.</p>
            <p><b>Twenty places.</b> I&apos;m keeping the founding group to twenty vendors so I can talk to each of you and fix what you find.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
