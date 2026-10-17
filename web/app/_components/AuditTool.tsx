'use client';
/* The free in-browser audit. Everything happens on the device: the paste box, a CSV read with FileReader,
   the scorer in lib/scorer.ts and the report. Nothing here makes a network request, and the
   Content-Security-Policy in next.config.ts (connect-src 'none', form-action 'none') forbids it anyway. */
import { useEffect, useRef, useState, type DragEvent, type FormEvent, type ReactNode } from 'react';
import { Report, type ReportOptions } from '@/components/Report';
import { SettingButton } from '@/components/Setting';
import { STRIPE_PAYMENT_LINK } from '@/lib/config';
import { parseMoney, parseStates, period, platformName } from '@/lib/report';
import { SAMPLE_CSV } from '@/lib/sample';
import { parse, score, summary, type Result, type Spend } from '@/lib/scorer';
import styles from './AuditTool.module.css';

const MAX_BYTES = 5 * 1024 * 1024;
const CATEGORY_LABEL: Record<string, string> = { photographer: 'photographer', venue: 'venue', dj: 'DJ', planner: 'planner' };
const SAMPLE_SPEND: Record<string, string> = { 'The Knot': '450', 'WeddingWire': '129' };

interface Audit {
  run: number;
  results: Result[];
  sources: string[];
  opts: ReportOptions;
}

/** `hand` is the hand-audit note, rendered on the server because it needs AUDIT_EMAIL. */
export function AuditTool({ hand }: { hand: ReactNode }) {
  const [paste, setPaste] = useState('');
  const [vname, setVname] = useState('');
  const [cat, setCat] = useState('photographer');
  const [statesText, setStatesText] = useState('');
  const [status, setStatusState] = useState<{ msg: string; err: boolean }>({ msg: '', err: false });
  const [drag, setDrag] = useState(false);
  const [audit, setAudit] = useState<Audit | null>(null);
  const [spendText, setSpendText] = useState<string[]>([]);
  const forceCsv = useRef(false);
  const runs = useRef(0);
  const pasteRef = useRef<HTMLTextAreaElement>(null);
  const resultRef = useRef<HTMLDivElement>(null);
  const headRef = useRef<HTMLHeadingElement>(null);

  const setStatus = (msg: string, err = false) => setStatusState({ msg, err });

  // The result appears instantly, scrolls into view, and focus moves to its heading (DESIGN.md section 8).
  useEffect(() => {
    if (!audit) return;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    resultRef.current?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    headRef.current?.focus({ preventScroll: true });
  }, [audit]);

  function run(raw: string, name: string, category: string, statesRaw: string, csv: boolean) {
    if (!raw.trim()) {
      setStatus('Paste some inquiries first, or try the sample.', true);
      pasteRef.current?.focus();
      return;
    }
    const rows = parse(raw, csv);
    if (!rows.length) {
      setStatus("I couldn't find any inquiries in that. See “What can I paste?” below the box.", true);
      return;
    }
    const vendor = name.trim();
    const states = parseStates(statesRaw);
    const results = score(rows, vendor, category, states);
    const isSample = raw === SAMPLE_CSV;
    const sources: string[] = [];
    results.forEach((r) => { const k = r.source || 'Unknown'; if (sources.indexOf(k) === -1) sources.push(k); });
    sources.sort();
    runs.current += 1;
    setAudit({
      run: runs.current,
      results,
      sources,
      opts: {
        variant: 'audit',
        title: 'Your lead audit',
        vendorLabel: isSample ? 'Dana Reyes Photography (fictional)' : (vendor || 'Your business'),
        category: CATEGORY_LABEL[category],
        states,
        period: period(results),
        sample: isSample,
      },
    });
    setSpendText(sources.map((src) => (isSample && SAMPLE_SPEND[src]) || ''));
    const s = summary(results, {});
    setStatus('Checked ' + s.total + (s.total === 1 ? ' inquiry: ' : ' inquiries: ') + s.real +
      (s.real === 1 ? ' looks real, ' : ' look real, ') + s.unclear + ' unclear, ' + s.fake + ' likely fake.');
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    run(paste, vname, cat, statesText, forceCsv.current);
  }

  function trySample() {
    setPaste(SAMPLE_CSV);
    forceCsv.current = false;
    setVname('Dana');
    setCat('photographer');
    setStatesText('OH');
    run(SAMPLE_CSV, 'Dana', 'photographer', 'OH', false);
  }

  function readFile(f: File | null | undefined) {
    if (!f) return;
    if (f.size > MAX_BYTES) { setStatus('That file is over 5 MB. Export a shorter date range and try again.', true); return; }
    const rd = new FileReader();
    rd.onload = () => {
      const text = String(rd.result || '');
      const csv = /\.(csv|tsv)$/i.test(f.name);
      setPaste(text);
      forceCsv.current = csv;
      setStatus('Loaded ' + f.name + '. Nothing was uploaded; the file was read on your device.');
      run(text, vname, cat, statesText, csv);
    };
    rd.onerror = () => { setStatus("That file couldn't be read. Try copying its contents into the box instead.", true); };
    rd.readAsText(f);
  }

  function onDrop(e: DragEvent<HTMLTextAreaElement>) {
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    setDrag(false);
    if (f) { e.preventDefault(); readFile(f); }
  }

  function again() {
    setAudit(null);
    setSpendText([]);
    setPaste('');
    forceCsv.current = false;
    setStatus('');
    pasteRef.current?.focus();
  }

  const spend: Spend = {};
  if (audit) {
    audit.sources.forEach((src, i) => {
      const n = parseMoney(spendText[i] || '');
      if (n !== null) spend[src] = n;
    });
  }

  return (
    <>
      <form className={styles.tool} id="audit-form" noValidate onSubmit={onSubmit}>
        <div>
          <div className="field">
            <label htmlFor="paste">Your inquiries</label>
            <textarea
              ref={pasteRef}
              className={styles.paste + (drag ? ' ' + styles.drag : '')}
              id="paste"
              name="paste"
              spellCheck={false}
              autoComplete="off"
              aria-describedby="paste-hint"
              placeholder={'Name: Megan Alvarez\nEmail: megan@example.com\nWedding date: June 12, 2027\nLocation: Franklin Park Conservatory, Columbus, OH\nGuests: 140\nMessage: Hi Dana! We loved your Franklin Park gallery...\n---\nHello Photographer, We are getting married and we need your service...'}
              value={paste}
              onChange={(e) => { setPaste(e.target.value); forceCsv.current = false; }}
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={onDrop}
            />
            <p className="hint" id="paste-hint">Paste the inquiry emails or messages one after another, with a line of three dashes (---) between them. A spreadsheet or CSV export with a Message column works too.</p>
          </div>
          <div className="row">
            <span className={styles.file}>
              <input
                type="file"
                id="file"
                accept=".csv,.tsv,.txt,text/csv,text/plain"
                aria-label="Upload a CSV export of your inquiries"
                onChange={(e) => { readFile(e.target.files && e.target.files[0]); e.target.value = ''; }}
              />
              <span className="btn ghost sm" aria-hidden="true">Upload a CSV export</span>
            </span>
            <button type="button" className="linkbtn" id="try-sample" onClick={trySample}>Try it with 30 sample inquiries</button>
          </div>
          <details className={styles.help}>
            <summary>What can I paste?</summary>
            <ul>
              <li>Inquiry emails from The Knot, WeddingWire, Zola or your website form, copied and pasted one after another. Put a line of three dashes (---) between inquiries. If each inquiry is a single paragraph, a blank line between them is enough.</li>
              <li>Labelled lines are read automatically: Name, Email, Phone, Wedding date, Location, Guests, Budget, Platform, Received and Message. Anything else is treated as the message.</li>
              <li>A spreadsheet or CSV export with a header row and a Message column. You can copy the cells straight from Google Sheets or Excel and paste them here.</li>
              <li>You can blank out names, emails and phone numbers first. The message checks still run; the email checks just won&apos;t.</li>
            </ul>
          </details>
        </div>
        <div>
          <div className={styles.privacy} role="note">
            <b>Nothing is uploaded.</b>
            <p>The check runs inside this page, on your device. What you paste or upload is never sent to me or anyone else, and it&apos;s gone when you close the tab.</p>
          </div>
          <div className="field">
            <label htmlFor="vname">Your first name</label>
            <input className="input" id="vname" name="vname" autoComplete="given-name" placeholder="Dana" aria-describedby="vname-hint"
              value={vname} onChange={(e) => setVname(e.target.value)} />
            <p className="hint" id="vname-hint">The name couples use when they write to you. Inquiries that use it count as more likely real.</p>
          </div>
          <div className="field">
            <label htmlFor="cat">What you do</label>
            <select className="select" id="cat" name="cat" aria-describedby="cat-hint" value={cat} onChange={(e) => setCat(e.target.value)}>
              <option value="photographer">Photographer</option>
              <option value="venue">Venue</option>
              <option value="dj">DJ</option>
              <option value="planner">Planner</option>
            </select>
            <p className="hint" id="cat-hint">Used to spot inquiries meant for a different kind of vendor.</p>
          </div>
          <div className="field">
            <label htmlFor="states">States you serve</label>
            <input className="input" id="states" name="states" autoComplete="off" autoCapitalize="characters" placeholder="OH, KY" aria-describedby="states-hint"
              value={statesText} onChange={(e) => setStatesText(e.target.value)} />
            <p className="hint" id="states-hint">Two-letter codes, separated by commas. Leave blank to skip the service-area check.</p>
          </div>
          <button className="btn" type="submit" style={{ width: '100%' }}>Run my audit</button>
          <p className={styles.status + (status.err ? ' ' + styles.err : '')} id="status" role="status" aria-live="polite">{status.msg}</p>
        </div>
      </form>

      <p className={styles.hand}>{hand}</p>

      <div className={styles.result} id="result" tabIndex={-1} ref={resultRef}>
        {audit && (
          <>
            <div className={styles.resultTop}>
              <h2 id="result-h" tabIndex={-1} ref={headRef}>Your contact sheet</h2>
              <div className="row no-print">
                <button type="button" className="btn ghost sm" id="print" onClick={() => window.print()}>Print or save as PDF</button>
                <button type="button" className="linkbtn" id="again" onClick={again}>Check another batch</button>
              </div>
            </div>
            <div className={styles.spend + ' no-print'}>
              <h3>What did you pay for these inquiries?</h3>
              <p>Enter what each platform cost you for the same stretch of time, usually one month. The numbers below update as you type.</p>
              <div className={styles.spendGrid}>
                {audit.sources.map((src, i) => (
                  <div className="field" style={{ margin: 0 }} key={audit.run + '-' + i}>
                    <label htmlFor={'spend-' + i}>{platformName(src)}</label>
                    <div className={styles.money}>
                      <span aria-hidden="true">$</span>
                      <input className="input" id={'spend-' + i} inputMode="decimal" autoComplete="off" placeholder="0"
                        value={spendText[i] || ''}
                        onChange={(e) => { const v = e.target.value; setSpendText((prev) => { const next = prev.slice(); next[i] = v; return next; }); }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div id="report-body" className="au" style={{ paddingTop: '28px' }}>
              <Report results={audit.results} spend={spend} o={audit.opts} />
            </div>
            <aside className={styles.offer + ' no-print'} aria-labelledby="offer-h">
              <div className="edge" aria-hidden="true"><span>Cull · founding members</span><span>20 places</span></div>
              <div>
                <h3 id="offer-h">Want this on every new inquiry, with a first reply drafted for the real ones?</h3>
                <p>Forward new inquiries as they land and get each one marked with the reasons, plus a short first reply for the real couples, ready for you to edit and send. Month to month, with a full refund in your first 30 days. <a className={styles.more} href="#founding">How it works</a></p>
              </div>
              <SettingButton s={STRIPE_PAYMENT_LINK} className="btn">Founding member, $39/month</SettingButton>
            </aside>
          </>
        )}
      </div>
    </>
  );
}
