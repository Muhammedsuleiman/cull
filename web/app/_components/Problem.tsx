import styles from './Problem.module.css';

const QUOTES: Array<{ text: string; who: string; href: string }> = [
  { text: '"All the inquiries are AI and scams and its been a year. Not 1 real lead."', who: 'Vendor review of The Knot, June 2026', href: 'https://www.trustpilot.com/review/theknot.com' },
  { text: '"After nearly three months of paying for the membership, we have received only three inquiries, two of which turned out to be scams."', who: 'Vendor review of The Knot, October 2026', href: 'https://www.trustpilot.com/review/theknot.com' },
  { text: '"I\'m paying 129 dollars a month for NOTHING"', who: 'Vendor review of WeddingWire, October 2026', href: 'https://www.trustpilot.com/review/www.weddingwire.com' },
  { text: '"The leads you get are mostly bots"', who: "Photographer's review of WeddingWire, September 2025", href: 'https://www.trustpilot.com/review/www.weddingwire.com' },
  { text: '"I have received numerous leads that appear to be spam, including suspicious messages with phone numbers spelled out in words"', who: 'Vendor review of WeddingWire, October 2026', href: 'https://www.trustpilot.com/review/www.weddingwire.com' },
];

export function Problem() {
  return (
    <section className="sec" id="problem" aria-labelledby="problem-h">
      <div className="wrap">
        <p className="kick">The problem</p>
        <h2 className="h2" id="problem-h">In vendors&apos; own words</h2>
        <p className="lede">Listings cost roughly <a href="https://planning.wedding/is-the-knot-worth-it-for-vendors">$50 to $1,200 a month on The Knot</a> depending on the market, often on a 12-month contract, and <a href="https://planning.wedding/weddingwire-listing-cost">around $125 to $150 a month on WeddingWire</a>. Here is what some of the vendors paying those fees have written in public reviews.</p>
        <div className={styles.quotes}>
          {QUOTES.map((q) => (
            <blockquote className={styles.quote} key={q.text}>
              <p>{q.text}</p>
              <footer>{q.who}, <a href={q.href}>Trustpilot</a></footer>
            </blockquote>
          ))}
        </div>

        <h3 className={styles.h3}>It has gone well beyond reviews</h3>
        <ul className={styles.press}>
          <li><span className={styles.d}>Apr 2025</span><span>The New Yorker asked &quot;Does The Knot Have a &apos;Fake Brides&apos; Problem?&quot;. More than twenty vendors described inquiries as &quot;robotic&quot; and &quot;eerily similar&quot; (<a href="https://floranext.com/are-fake-brides-wasting-florists-time-what-you-need-to-know/">summary from Floranext</a>).</span></li>
          <li><span className={styles.d}>Apr 2025</span><span>Vendors filed a proposed class action in California federal court alleging The Knot&apos;s leads were mostly fake (<a href="https://www.mealeys.com/mealeys/articles/2331884">Mealey&apos;s</a>).</span></li>
          <li><span className={styles.d}>Mar and Oct 2025</span><span>Senator Chuck Grassley raised vendor complaints with the FTC in March and wrote again that October, saying his office had received nearly 200 allegations (<a href="https://www.aol.com/articles/republican-senator-wants-investigation-popular-145815916.html">report</a>, <a href="https://www.grassley.senate.gov/news/news-releases/grassley-presses-ftc-to-investigate-alleged-fraud-deceptive-business-practices-at-wedding-website-the-knot">Senator Grassley&apos;s release</a>).</span></li>
          <li><span className={styles.d}>Apr 2025</span><span>The Knot denies sending fake leads. It says fewer than 1% of leads were marked as spam by vendors in 2024 and that it is investing more in spam detection (<a href="https://pros.weddingpro.com/blog/news-and-events/taking-action-on-feedback">WeddingPro, April 2025</a>).</span></li>
        </ul>
        <p className="lede" style={{ marginTop: '24px' }}>Neither side&apos;s numbers can be checked from outside. Your own inbox can, and that is what the audit is for.</p>

        <h3 className={styles.h3}>And the real ones go to whoever answers first</h3>
        <p className="muted">When most of the inbox is noise, the couple who did write in properly waits while you dig through it. Couples often contact several vendors at once, so a slow reply can cost you the booking.</p>
      </div>
    </section>
  );
}
