import { FrameMark, LogoRing } from '@/components/marks';
import type { Mark } from '@/lib/report';
import styles from './Hero.module.css';

// Six invented inquiries from the sample roll, in the order the static page showed them.
const FRAMES: Array<{ platform: string; date: string; msg: string; mark: Mark; no: string }> = [
  { platform: 'The Knot', date: 'Jun 12', mark: 'real', no: '1A', msg: 'We found you on The Knot and loved the gallery from the Franklin Park Conservatory wedding on your blog.' },
  { platform: 'The Knot', date: 'No date', mark: 'fake', no: '2A', msg: 'Hello Photographer, We are getting married and we need your service for our wedding. Kindly get back to me with your price and availability.' },
  { platform: 'The Knot', date: 'Apr 10', mark: 'fake', no: '9A', msg: 'Hello dear, money is not a problem, we want the very best. Please text me on six one four five five five zero one nine nine.' },
  { platform: 'The Knot', date: 'Aug 14', mark: 'real', no: '16A', msg: 'A friend of ours (Lauren, married at Hayes Hall last year) recommended you.' },
  { platform: 'WeddingWire', date: 'May 15', mark: 'fake', no: '5A', msg: 'Hello Photographer, We are getting married and need your service for our wedding. Kindly get back to me with your price and availability.' },
  { platform: 'The Knot', date: 'Aug 21', mark: 'check', no: '7A', msg: 'Does your venue have availability for 150 guests on August 21? Also do you provide in-house catering?' },
];

export function Hero() {
  return (
    <section className={styles.hero} aria-labelledby="hero-h">
      <div>
        <p className={styles.eye}>For wedding photographers, venues, DJs and planners</p>
        <h1 className={styles.h1} id="hero-h">
          How many of last month&apos;s wedding inquiries were <span className={styles.ringed}>real?<LogoRing /></span>
        </h1>
        <p className="lede">Paste your recent inquiries from The Knot, WeddingWire or anywhere else. In a few seconds you get a contact sheet that marks each one looks real, unclear or likely fake, gives the reason for each, and works out what each real lead cost you.</p>
        <p className="muted" style={{ margin: 0 }}>It&apos;s free, there&apos;s no sign-up, and nothing you paste leaves this page.</p>
        <div className={styles.ctas}>
          <a className="btn" href="#audit">Check my inquiries</a>
          <a className="btn ghost" href="/sample-audit">See a sample report</a>
        </div>
        <p className={styles.ind}>Cull is independent. It has no connection to The Knot, WeddingWire, WeddingPro or any lead platform.</p>
      </div>
      <figure className={styles.heroSheet}>
        <figcaption className="sr">Sample contact sheet: six invented inquiries. Two are circled as looking real, three are crossed out as likely fake and one has a question mark.</figcaption>
        <div className="sheet" aria-hidden="true">
          <div className="edge"><span>Cull 30 · sample roll</span><span>Dana Reyes Photography (fictional)</span><span>▸ 1A</span></div>
          <ol className="frames">
            {FRAMES.map((f) => (
              <li className="fr" key={f.no}>
                <span className="who"><span>{f.platform}</span><span>{f.date}</span></span>
                <span className={styles.msg}>{f.msg}</span>
                <FrameMark kind={f.mark} />
                <span className="no">{f.no}</span>
              </li>
            ))}
          </ol>
          <div className="edge b"><span>Circled: looks real</span><span>?: unclear</span><span>Crossed: likely fake</span></div>
        </div>
        <span className={styles.note} aria-hidden="true" style={{ left: '2%', top: 0 }}>real!</span>
        <span className={styles.note} aria-hidden="true" style={{ right: '3%', bottom: '2px' }}>same words ×6</span>
      </figure>
    </section>
  );
}
