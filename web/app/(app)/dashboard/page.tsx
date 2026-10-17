/* The contact sheet (direction A): every inquiry of the month as a numbered frame in arrival order, marked
   looks real (circle), unclear (?) or likely fake (cross), with the reasons, the reply draft and the month's
   cost per real lead from the spend the vendor enters. Same markup and classes as the report (globals.css). */
import type { Metadata } from 'next';
import { BigRing, FrameMark, Icon, Strike } from '@/components/marks';
import { apiGet, requireMe, type Me } from '@/lib/api';
import {
  frameNo, GROUP_NOTE, GROUP_TITLE, groupOrder, platformName, platformShort, shortDate, shortName, VERDICT, VERDICT_ORDER,
} from '@/lib/report';
import { money, money0, MONTHS, type CostRow, type Result, type Summary } from '@/lib/scorer';
import founding from '../../_components/Founding.module.css';
import { CheckoutButton, CopyDraft, SpendForm } from '../_components/client';
import styles from '../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Contact sheet · Cull' } };

type Inq = Result & {
  seq: number; inquiry_id: string; draft: string | null; draft_status: string; notify_status: string;
  first_label: string | null; arrived_at: string; parser: string;
};
interface Month {
  month: string; months: string[]; inquiries: Inq[]; spend: Record<string, number>; summary: Summary;
  platforms: CostRow[]; held: number;
}
type SP = Promise<{ [k: string]: string | string[] | undefined }>;

const signed = (w: number) => (w > 0 ? '+' : '−') + Math.abs(w);
const monthLabel = (m: string) => MONTHS[Number(m.slice(5, 7)) - 1] + ' ' + m.slice(0, 4);

function Join({ me }: { me: Me }) {
  const full = me.billing.seats_left <= 0;
  return (
    <section aria-labelledby="join-h" style={{ margin: '0 0 32px' }}>
      <div className={founding.env} style={{ marginTop: 0 }}>
        <div className={founding.envcard}>
          <div className={founding.flap}><span>Founding member</span><span>{full ? 'Places taken' : me.billing.seats_left + ' of ' + me.billing.cap + ' places left'}</span></div>
          <div className={founding.body}>
            <h2 id="join-h" className="sr">Become a founding member</h2>
            <div className={founding.price}><b>$39</b><span>a month · every platform</span></div>
            <ul className={founding.tick}>
              <li><i aria-hidden="true"></i><span>Your forwarding address is ready: <b>{me.account.forwarding_address}</b></span></li>
              <li><i aria-hidden="true"></i><span>Every forwarded inquiry checked within minutes, with the reasons, and a first reply drafted for the real ones.</span></li>
              <li><i aria-hidden="true"></i><span>Nothing is ever sent to a couple. You copy, edit and send.</span></li>
            </ul>
            {full
              ? <p>The twenty founding places are taken. Email me and I&apos;ll tell you when the next plan opens.</p>
              : <CheckoutButton label="Pay $39 a month with Stripe" />}
          </div>
        </div>
        <div className={founding.terms}>
          <p><b>Price locked while you stay.</b> $39 a month for every platform you use.</p>
          <p><b>Month to month.</b> Cancel any time from Settings.</p>
          <p><b>Refund guarantee.</b> If in your first 30 days it isn&apos;t worth $39, email me for a full refund.</p>
          {me.forwarding.inquiries_total > 0 && <p><b>Waiting for you.</b> Inquiries you&apos;ve already forwarded are on this sheet, and the recent ones are checked and emailed as soon as your membership starts.</p>}
        </div>
      </div>
    </section>
  );
}

function Draft({ q }: { q: Inq }) {
  if (q.label === 'Likely fake') return null;
  if (q.draft_status === 'ready' && q.draft) {
    return (
      <div className={styles.draftBox}>
        <div className="mailbox">
          <div className="meta"><span>{'Your reply to ' + (q.name.split(/\s+/)[0] || 'them')}</span><CopyDraft text={q.draft} /></div>
          {q.draft.split(/\n{2,}/).map((p, i) => <p key={i}>{p}</p>)}
        </div>
      </div>
    );
  }
  const note: Record<string, string> = {
    pending: 'Writing the reply draft.',
    failed: 'The reply draft is running late. It will be emailed to you and appear here as soon as it’s ready.',
    none: q.notify_status === 'held' ? 'Waiting for your membership to start.' : '',
    skipped: '',
  };
  return note[q.draft_status] ? <p className={styles.draftState}>{note[q.draft_status]}</p> : null;
}

export default async function Dashboard({ searchParams }: { searchParams: SP }) {
  const sp = await searchParams;
  const want = typeof sp.month === 'string' && /^\d{4}-\d{2}$/.test(sp.month) ? sp.month : '';
  const me = await requireMe('/dashboard' + (want ? '?month=' + want : ''));
  const data = (await apiGet<Month>('/api/inquiries' + (want ? '?month=' + want : ''))).data;
  if (!data) throw new Error('Could not load your inquiries.');
  const results = data.inquiries;
  const s = data.summary;
  const hasSpend = Object.keys(data.spend).length > 0;
  const i = data.months.indexOf(data.month);
  const prev = i > 0 ? data.months[i - 1] : null;
  const next = i >= 0 && i < data.months.length - 1 ? data.months[i + 1] : null;
  const spendPlatforms = Array.from(new Set(['The Knot', 'WeddingWire', ...Object.keys(data.spend),
    ...data.platforms.map((p) => p.source).filter((p) => p !== 'Unknown' && p !== 'Website form')]));
  const hide = hasSpend ? ' hide' : '';
  const welcome = sp.welcome === '1';

  const counts = (
    <ul className="count" aria-label="Results">
      <li><Icon kind="real" /><b>{s.real}</b><span>look real</span></li>
      <li><Icon kind="check" /><b>{s.unclear}</b><span>unclear, worth a quick check</span></li>
      <li><Icon kind="fake" /><b>{s.fake}</b><span>likely fake</span></li>
    </ul>
  );

  return (
    <>
      {welcome && (
        <div className={styles.fact} role="status">
          <span className="lbl">{me.billing.entitled ? 'Welcome to Cull' : 'Payment received'}</span>
          {me.billing.entitled
            ? <>You&apos;re a founding member. Your welcome email has the set-up steps, and they&apos;re on the <a href="/setup">forwarding page</a> too.</>
            : <>Stripe is confirming your payment. Refresh this page in a moment.</>}
        </div>
      )}
      {!me.billing.entitled && <Join me={me} />}
      {me.billing.status === 'past_due' && (
        <div className={styles.fact} role="alert"><span className="lbl">Payment</span>Your last payment didn&apos;t go through. Inquiries are still being checked while Stripe retries. Update your card in <a href="/settings">Settings</a>.</div>
      )}
      {me.forwarding.gmail_code && (
        <div className={styles.fact}>
          <span className="lbl">Gmail forwarding confirmation code</span>
          <span className={styles.addr}>{me.forwarding.gmail_code}</span>
          <p className={styles.note}>Type it into Gmail (Settings, See all settings, Forwarding and POP/IMAP) to finish turning on forwarding{me.forwarding.gmail_link ? <>, or <a href={me.forwarding.gmail_link}>confirm with Gmail&apos;s link</a></> : null}.</p>
        </div>
      )}

      <div className={styles.spread}>
        <div>
          <p className="kick">Contact sheet</p>
          <h1 className={styles.title}>{monthLabel(data.month)}</h1>
        </div>
        <nav className={styles.months} aria-label="Months">
          {prev ? <a href={'/dashboard?month=' + prev}>{'← ' + monthLabel(prev)}</a> : <span aria-disabled="true">←</span>}
          {next ? <a href={'/dashboard?month=' + next}>{monthLabel(next) + ' →'}</a> : <span aria-disabled="true">→</span>}
        </nav>
      </div>
      <p className={styles.sub} style={{ marginBottom: 0 }}>
        Forward new inquiries to <b className={styles.code}>{me.account.forwarding_address}</b>. <a href="/setup">How to set up forwarding</a>.
      </p>

      {results.length === 0 ? (
        <div className={styles.panel} style={{ marginTop: 28 }}>
          <h2>No inquiries this month yet</h2>
          <p>Once forwarding is on, each new inquiry from The Knot, WeddingWire or your website form appears here as a frame, marked with the reasons, and comes to your inbox within a few minutes.</p>
          <p><a href="/setup">Set up forwarding in Gmail or Outlook</a></p>
        </div>
      ) : (
        <>
          {hasSpend ? (
            <div className="big">
              <div className="num">
                <span className="k">What the platforms quote</span>
                <span className="v dim">{money(s.per_inquiry)}<Strike /></span>
                <span className="s">{'per inquiry: ' + money0(s.spend) + ' ÷ ' + s.paid}</span>
              </div>
              <div className="num">
                <span className="k">What a real lead cost you</span>
                <span className="v">{money(s.per_real)}{s.per_real !== null ? <BigRing /> : null}</span>
                <span className="s">{'per real lead this month: ' + money0(s.spend) + ' ÷ ' + s.paid_real +
                  (s.per_real_if_unclear_real !== null ? ' (' + money(s.per_real_if_unclear_real) + ' if every unclear one is real)' : '')}</span>
              </div>
              {counts}
            </div>
          ) : (
            <div className="big">
              <div className="num">
                <span className="k">What the platforms quote</span>
                <span className="v empty">Add your spend</span>
                <span className="s"><a href="#spend">Enter what you pay each month</a> to see the cost per inquiry.</span>
              </div>
              <div className="num">
                <span className="k">What a real lead cost you</span>
                <span className="v empty">Add your spend</span>
                <span className="s">Your monthly listing fees divided by the inquiries that look real.</span>
              </div>
              {counts}
            </div>
          )}

          <figure className="sheet" aria-labelledby="sheet-cap">
            <div className="edge">
              <span id="sheet-cap">{'All ' + s.total + ' inquiries this month, in order of arrival'}</span>
              <span aria-hidden="true">{'Cull ' + data.month}</span>
            </div>
            <ol className="frames">
              {results.map((r, idx) => {
                const no = frameNo(r, idx);
                return (
                  <li className="fr" key={r.inquiry_id}>
                    <a href={'#q' + no}><span className="sr">{'Frame ' + no + ', ' + (r.name || 'no name') + ': ' + r.label}</span></a>
                    <span className="who" aria-hidden="true">{platformShort(r.source)}</span>
                    <span className="nm" aria-hidden="true">{shortName(r.name)}</span>
                    <span className="dt" aria-hidden="true">{shortDate(r.wedding_date) || 'No date'}</span>
                    <FrameMark kind={VERDICT[r.label]} />
                    <span className="no" aria-hidden="true">{no + 'A'}</span>
                  </li>
                );
              })}
            </ol>
            <div className="edge b" aria-hidden="true"><span>○ looks real</span><span>? unclear</span><span>✕ likely fake</span></div>
          </figure>
        </>
      )}

      <div className={styles.panel} style={{ marginTop: 24 }}>
        <SpendForm platforms={spendPlatforms} spend={data.spend} />
      </div>

      {results.length > 0 && (
        <div className="plat-wrap" role="region" aria-label="By platform" tabIndex={0}>
          <table className="plat">
            <caption>By platform, this month</caption>
            <thead>
              <tr>
                <th scope="col">Platform</th>
                <th scope="col" className="r">Inquiries</th>
                <th scope="col" className="r">Real</th>
                <th scope="col" className={'r' + hide}>Unclear</th>
                <th scope="col" className={'r' + hide}>Likely fake</th>
                {hasSpend && <th scope="col" className="r hide">Spend</th>}
                {hasSpend && <th scope="col" className="r hide">Per inquiry</th>}
                {hasSpend && <th scope="col" className="r">Per real lead</th>}
              </tr>
            </thead>
            <tbody>
              {data.platforms.map((c) => (
                <tr key={c.source}>
                  <th scope="row">{platformName(c.source)}</th>
                  <td className="r">{c.total}</td>
                  <td className="r">{c.real}</td>
                  <td className={'r' + hide}>{c.unclear}</td>
                  <td className={'r' + hide}>{c.fake}</td>
                  {hasSpend && <td className="r hide">{money(c.spend)}</td>}
                  {hasSpend && <td className="r hide">{money(c.per_inquiry)}</td>}
                  {hasSpend && (
                    <td className="r">
                      <b>{money(c.per_real)}</b>
                      {c.unclear > 0 && c.per_real_if_unclear_real !== null && c.spend !== null
                        ? <small>{money(c.per_real_if_unclear_real) + ' if unclear are real'}</small> : null}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {VERDICT_ORDER.map((label) => {
        const g = groupOrder(results, label) as Array<[number, Inq]>;
        if (!g.length) return null;
        const v = VERDICT[label];
        return (
          <section className="group" aria-labelledby={'g-' + v} key={label}>
            <h2 id={'g-' + v}><Icon kind={v} />{GROUP_TITLE[label] + ' (' + g.length + ')'}</h2>
            <p>{GROUP_NOTE[label]}</p>
            <div className="cards">
              {g.map(([idx, r]) => {
                const no = frameNo(r, idx);
                const meta = [platformName(r.source), 'wedding ' + (shortDate(r.wedding_date) || r.wedding_date || 'date not given')];
                if (r.location) meta.push(r.location);
                if (r.received_at) meta.push('received ' + r.received_at);
                return (
                  <article className="nt" id={'q' + no} key={r.inquiry_id}>
                    <div className="h">
                      <span>{'Frame ' + no + 'A · score ' + (r.score > 0 ? '+' : '') + r.score}</span>
                      <b>{r.label}</b>
                    </div>
                    <h3>{r.name || 'No name given'}</h3>
                    <p className="m">{meta.join(' · ')}</p>
                    {(r.email || r.phone) && <p className="m" style={{ marginTop: -6 }}>{[r.email, r.phone].filter(Boolean).join(' · ')}</p>}
                    <ul>
                      {r.signals.length ? r.signals.map((x, j) => (
                        <li key={j}><span className={'w' + (x.weight > 0 ? '' : ' neg')}>{signed(x.weight)}</span><span>{x.label + (x.detail ? ': ' + x.detail : '')}</span></li>
                      )) : <li><span className="w neg">0</span><span>No warning signs</span></li>}
                    </ul>
                    {r.first_label && r.first_label !== r.label && (
                      <p className={styles.draftState}>{'Emailed to you as ' + r.first_label.toLowerCase() + '. Re-marked after a later inquiry matched it or your settings changed.'}</p>
                    )}
                    <Draft q={r} />
                    <details>
                      <summary>Read the message</summary>
                      <blockquote>{r.message || '(no message)'}</blockquote>
                    </details>
                  </article>
                );
              })}
            </div>
          </section>
        );
      })}

      <div className="fine">
        <ul>
          <li>This is a screening score built from public warning signs. It is not proof that any inquiry is fake, and a real couple can trip a sign.</li>
          <li>If you ask a platform for credit, describe the problem in the platform&apos;s own terms (duplicate, unreachable contact, wrong service, outside your area). Don&apos;t call a person a fake.</li>
          <li>{'Cost per real lead uses the monthly spend you entered and counts only those platforms. Inquiries are deleted ' + me.retention_days + ' days after they arrive.'}</li>
        </ul>
      </div>
    </>
  );
}
