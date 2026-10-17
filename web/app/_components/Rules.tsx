import { RUBRIC } from '@/lib/scorer';
import styles from './Rules.module.css';

export function Rules() {
  return (
    <section className="sec" id="rules" aria-labelledby="rules-h">
      <div className="wrap">
        <p className="kick">What gets checked</p>
        <h2 className="h2" id="rules-h">The rules are published, so you can judge them yourself</h2>
        <p className="lede">Each warning sign adds points and each sign of a genuine couple takes points away. Four points or more is marked likely fake, zero or less looks real, and anything in between is unclear.</p>
        {/* Generated from the scorer's own rubric, so the published rules can't drift from the ones applied. */}
        <ul className={styles.chips} aria-label="Warning signs and their points">
          {RUBRIC.map(([key, weight, label, explain]) => (
            <li className={styles.chip + (weight < 0 ? ' ' + styles.neg : '')} title={explain} key={key}>
              <b>{(weight > 0 ? '+' : '−') + Math.abs(weight)}</b> {label}
            </li>
          ))}
        </ul>
        <p className="muted" style={{ marginTop: '22px' }}>These are the same warning signs <a href="https://pros.weddingpro.com/blog/how-to-spot-fake-lead-wedding-scam">WeddingPro</a> and <a href="https://loverly.com/planning/how-to/how-wedding-vendors-can-spot-scammy-inquiries">Loverly</a> tell vendors to look for. The audit applies them to every inquiry the same way and adds up the cost. It is a screening score. It is not proof, and a real couple can trip a warning sign, so you see every inquiry and every reason and make the call yourself.</p>
        <p><a href="/sample-audit">See a full sample report</a>, including the reasons for each inquiry and example first replies.</p>
      </div>
    </section>
  );
}
