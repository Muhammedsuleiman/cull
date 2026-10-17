/* The lead audit report. Same markup and class names as render_report_body in demo/score.py, so the
   report styles in app/globals.css (REPORT-CSS block, shared with score.py) apply unchanged.

   variant "audit": the in-browser free audit (no H1, "Add your spend" slots before any spend is entered).
   variant "file":  the report score.py writes (H1, meta line, drafts and the rubric table). */
import type { Result, Spend } from '@/lib/scorer';
import { costTable, FAKE_AT, money, money0, REAL_AT, RUBRIC, summary } from '@/lib/scorer';
import {
  draftReply, frameNo, GROUP_NOTE, GROUP_TITLE, groupOrder, platformName, platformShort,
  shortDate, shortName, VERDICT, VERDICT_ORDER,
} from '@/lib/report';
import { BigRing, FrameMark, Icon, Strike } from './marks';

export interface ReportOptions {
  variant: 'audit' | 'file';
  title: string;
  vendorLabel: string;
  category: string;
  states: string[];
  period: string;
  sample: boolean;
  /** file variant: how many first-reply drafts to show. */
  drafts?: number;
  /** file variant: the vendor's first name, used to sign the drafts. */
  vendorName?: string;
}

const signed = (w: number) => (w > 0 ? '+' : '−') + Math.abs(w);

function Reasons({ r }: { r: Result }) {
  if (!r.signals.length) {
    return <li><span className="w neg">0</span><span>No warning signs</span></li>;
  }
  return (
    <>
      {r.signals.map((s, i) => (
        <li key={i}>
          <span className={'w' + (s.weight > 0 ? '' : ' neg')}>{signed(s.weight)}</span>
          <span>{s.label + (s.detail ? ': ' + s.detail : '')}</span>
        </li>
      ))}
    </>
  );
}

export function Report({ results, spend, o }: { results: Result[]; spend: Spend; o: ReportOptions }) {
  const s = summary(results, spend);
  const hasSpend = Object.keys(spend).length > 0;
  const file = o.variant === 'file';
  const states = o.states.slice().sort().join(', ') || 'all areas';
  const hide = hasSpend ? ' hide' : '';
  const unl = results.filter((r) => r.labelled === false).length;

  const counts = (
    <ul className="count" aria-label="Results">
      <li><Icon kind="real" /><b>{s.real}</b><span>look real</span></li>
      <li><Icon kind="check" /><b>{s.unclear}</b><span>unclear, worth a quick check</span></li>
      <li><Icon kind="fake" /><b>{s.fake}</b><span>likely fake</span></li>
    </ul>
  );

  let big;
  if (hasSpend) {
    const alt = s.per_real_if_unclear_real !== null ? ' (' + money(s.per_real_if_unclear_real) + ' if every unclear one is real)' : '';
    big = (
      <div className="big">
        <div className="num">
          <span className="k">What the platforms quote</span>
          <span className="v dim">{money(s.per_inquiry)}<Strike /></span>
          <span className="s">{'per inquiry: ' + money0(s.spend) + ' ÷ ' + s.paid}</span>
        </div>
        <div className="num">
          <span className="k">What a real lead cost you</span>
          <span className="v">{money(s.per_real)}{s.per_real !== null ? <BigRing /> : null}</span>
          <span className="s">{'per real lead: ' + money0(s.spend) + ' ÷ ' + s.paid_real + alt}</span>
        </div>
        {counts}
      </div>
    );
  } else if (file) {
    big = <div className="big nospend">{counts}</div>;
  } else {
    big = (
      <div className="big">
        <div className="num">
          <span className="k">What the platforms quote</span>
          <span className="v empty">Add your spend</span>
          <span className="s">Enter what you paid above to see the cost per inquiry.</span>
        </div>
        <div className="num">
          <span className="k">What a real lead cost you</span>
          <span className="v empty">Add your spend</span>
          <span className="s">Your listing fee divided by the inquiries that look real.</span>
        </div>
        {counts}
      </div>
    );
  }

  const real = results.filter((r) => r.label === 'Looks real');
  const drafts = file && o.drafts && real.length
    ? real.slice().sort((a, b) => (a.received_at < b.received_at ? -1 : a.received_at > b.received_at ? 1 : 0)).slice(0, o.drafts)
    : [];

  return (
    <>
      <div className="au-head">
        <span>{'Roll ' + s.total + ' · ' + o.title}</span>
        <span>{o.vendorLabel + ' · ' + o.category + ' · ' + states}</span>
        <span>{o.period}</span>
      </div>
      {o.sample && (file ? (
        <p className="sample">Sample report. Every inquiry, name, email and phone number below is invented to show what an audit looks like. Emails use reserved example domains and phones use the 555-01xx range set aside for fiction, except the throwaway-inbox examples. The vendor is fictional too.</p>
      ) : (
        <p className="sample">Sample data. Every inquiry, name, email and phone number here is invented to show what an audit looks like. The vendor, Dana Reyes Photography, is fictional.</p>
      ))}
      {file && <h1>{o.title}</h1>}
      {file && <p className="au-meta">{o.vendorLabel + ' · ' + o.category + ' · ' + o.period + ' · ' + s.total + ' inquiries reviewed'}</p>}
      {big}
      {unl > 0 && (
        <p className="au-note">
          {(unl > 1 ? unl + ' of these were' : 'One of these was') +
            ' pasted as a plain message with no form fields, so the missing-details and no-contact checks were skipped for ' +
            (unl > 1 ? 'them' : 'it') + '.'}
        </p>
      )}

      <figure className="sheet" aria-labelledby="sheet-cap">
        <div className="edge">
          <span id="sheet-cap">{'All ' + s.total + ' inquiries, in order of arrival'}</span>
          <span aria-hidden="true">{'Cull ' + s.total}</span>
        </div>
        <ol className="frames">
          {results.map((r, i) => {
            const no = frameNo(r, i);
            return (
              <li className="fr" key={i}>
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

      <div className="plat-wrap" role="region" aria-label="By platform" tabIndex={0}>
        <table className="plat">
          <caption>By platform</caption>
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
            {costTable(results, spend).map((c) => (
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

      {VERDICT_ORDER.map((label) => {
        const g = groupOrder(results, label);
        if (!g.length) return null;
        const v = VERDICT[label];
        return (
          <section className="group" aria-labelledby={'g-' + v} key={label}>
            <h2 id={'g-' + v}><Icon kind={v} />{GROUP_TITLE[label] + ' (' + g.length + ')'}</h2>
            <p>{GROUP_NOTE[label]}</p>
            <div className="cards">
              {g.map(([i, r]) => {
                const no = frameNo(r, i);
                const meta = [platformName(r.source), 'wedding ' + (shortDate(r.wedding_date) || r.wedding_date || 'date not given')];
                if (r.received_at) meta.push('received ' + r.received_at);
                return (
                  <article className="nt" id={'q' + no} key={i}>
                    <div className="h">
                      <span>{'Frame ' + no + 'A · score ' + (r.score > 0 ? '+' : '') + r.score}</span>
                      <b>{r.label}</b>
                    </div>
                    <h3>{r.name || 'No name given'}</h3>
                    <p className="m">{meta.join(' · ')}</p>
                    <ul><Reasons r={r} /></ul>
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

      {drafts.length > 0 && (
        <section className="group" aria-labelledby="g-drafts">
          <h2 id="g-drafts">First-reply drafts for real leads</h2>
          <p>In the paid version these are written in your voice from your packages and come back to you to edit and send. This report uses a simple template so you can see the shape. Text in [brackets] is for you to fill in.</p>
          <div className="drafts">
            {drafts.map((r, i) => (
              <div className="mailbox" key={i}>
                <div className="meta">
                  <span>{'To ' + (r.name || 'the couple') + ' · via ' + platformName(r.source)}</span>
                  <span>Draft</span>
                </div>
                {draftReply(r, o.vendorName || '').map((p, j) => <p key={j}>{p}</p>)}
              </div>
            ))}
          </div>
        </section>
      )}

      {file && (
        <section className="group" aria-labelledby="g-how">
          <h2 id="g-how">How the score works</h2>
          <p>{'Each warning sign adds points and each sign of a genuine couple takes points away. A score of ' + FAKE_AT +
            ' or more is marked likely fake, ' + REAL_AT + ' or less looks real, and anything in between is unclear.'}</p>
          <div className="rubric-wrap" role="region" aria-label="Scoring rules" tabIndex={0}>
            <table className="rubric">
              <thead><tr><th scope="col">Signal</th><th scope="col">Points</th><th scope="col">What it means</th></tr></thead>
              <tbody>
                {RUBRIC.map(([k, wt, lab, expl]) => (
                  <tr key={k}>
                    <td>{lab}</td>
                    <td className={'p' + (wt > 0 ? '' : ' neg')}>{signed(wt)}</td>
                    <td>{expl}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <div className="fine">
        <ul>
          <li>This is a screening score built from public warning signs. It is not proof that any inquiry is fake, and a real couple can trip a sign.</li>
          <li>If you ask a platform for credit, describe the problem in the platform&apos;s own terms (duplicate, unreachable contact, wrong service, outside your area). Don&apos;t call a person a fake.</li>
          <li>{file
            ? 'Cost per real lead counts only the paid platforms entered. It does not tell you how many leads became bookings.'
            : 'Cost per real lead counts only the platforms you entered a spend for. It does not tell you how many leads became bookings.'}</li>
        </ul>
      </div>
    </>
  );
}
