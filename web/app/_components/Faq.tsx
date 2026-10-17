import { MailLink } from '@/components/Setting';
import { CONTACT_EMAIL } from '@/lib/config';
import styles from './Faq.module.css';

export function Faq() {
  return (
    <section className="sec" id="faq" aria-labelledby="faq-h">
      <div className="wrap">
        <p className="kick">Questions</p>
        <h2 className="h2" id="faq-h">Before you paste anything</h2>
        <div className={styles.faq}>
          <details><summary>Does what I paste get uploaded?</summary><p>No. The free audit on this page runs entirely in your browser. What you paste or upload stays on your device and is gone when you close the tab. The page is set up so it can&apos;t send it anywhere.</p></details>
          <details><summary>Are you connected to The Knot or WeddingWire?</summary><p>No. Cull is independent and isn&apos;t paid by any lead platform. That matters here: the company selling you leads has a reason to grade them generously.</p></details>
          <details><summary>Do I have to give you my Knot or WeddingWire login?</summary><p>No, never. You paste or forward messages that already land in your inbox. If anyone asks for your platform password, including someone claiming to be me, don&apos;t give it.</p></details>
          <details><summary>Do you contact the couples?</summary><p>No. I don&apos;t email, call or message anyone who sent you an inquiry. Replies only go out when you send them.</p></details>
          <details><summary>How can you tell an inquiry is fake?</summary><p>I can&apos;t prove it, and the report never says so. It adds up published warning signs and marks each inquiry looks real, unclear or likely fake, with the reasons. A real couple sometimes types the wrong year or contacts the wrong kind of vendor, which is why &quot;unclear&quot; exists and why you see everything.</p></details>
          <details><summary>Will this get me refunds from the platforms?</summary><p>I can&apos;t promise that. Each platform decides its own credits. What you get is a dated, itemised record of what came in, which is better than a general complaint when you ask for credit or negotiate a renewal. If you do ask, describe the problem in the platform&apos;s own terms (duplicate, unreachable contact, wrong service, outside your area) rather than calling anyone a fake.</p></details>
          <details><summary>What if most of my inquiries turn out to be real?</summary><p>Then you&apos;ve learned your listing is working, for free, and you have a real cost per lead to plan with. The reply drafts may still be worth it to you, but I&apos;d rather you knew before paying.</p></details>
          <details><summary>Which kinds of vendors is this for?</summary><p>Photographers, venues, DJs and planners first. Videographers, florists and other wedding vendors are welcome to the free audit too. The checks adjust for your category, so a question about capacity sent to a venue doesn&apos;t count against it.</p></details>
          <details><summary>Which platforms?</summary><p>Anything that arrives by email: The Knot, WeddingWire, Zola, Here Comes The Guide, Thumbtack, your own website form. If your platform only shows inquiries inside its app, copy the messages across or send me screenshots for a hand audit.</p></details>
          <details><summary>Who is behind this?</summary><p>I&apos;m Subomi, an independent software developer. I built this after reading vendor complaints about paid leads on review sites and in the press. It&apos;s a small operation, and you&apos;ll be dealing with me directly at <MailLink s={CONTACT_EMAIL} />.</p></details>
          <details><summary>What happens after I join?</summary><p>You get your own forwarding address straight away, with step-by-step instructions for Gmail and Outlook. From then on each forwarded inquiry comes back to you within a few minutes, marked with the reasons, and the real ones come with a first reply drafted from your packages and your past replies. The audit on this page stays free, and if the founding plan isn&apos;t worth $39 in your first 30 days, email me for a full refund.</p></details>
        </div>
      </div>
    </section>
  );
}
