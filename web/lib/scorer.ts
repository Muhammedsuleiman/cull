/* Cull scorer: a line-for-line port of demo/score.py (parser, rubric, costs).
   Keep the two in step. `node demo/parity.mjs` and `npm test` fail if they disagree.
   This file has no imports and uses only erasable TypeScript, so Node can load it directly. */

export type SignalKey =
  | 'disposable_email' | 'phone_in_words' | 'payment_scam' | 'off_platform' | 'software_request'
  | 'duplicate_text' | 'wrong_category' | 'date_in_past' | 'date_mismatch' | 'money_bait'
  | 'no_contact' | 'missing_most' | 'missing_some' | 'generic_greeting' | 'template_phrasing'
  | 'numeric_email' | 'very_short' | 'out_of_area' | 'names_vendor' | 'specific_reference'
  | 'complete_details';

export type Verdict = 'Looks real' | 'Unclear' | 'Likely fake';
export type Category = 'photographer' | 'venue' | 'dj' | 'planner';

export type Field =
  | 'id' | 'received_at' | 'source' | 'name' | 'email' | 'phone'
  | 'wedding_date' | 'location' | 'guest_count' | 'budget' | 'message';

export type Row = Record<Field, string> & { labelled: boolean };

export interface Signal {
  signal: SignalKey;
  weight: number;
  label: string;
  detail: string | null;
}

export type Result = Row & { score: number; label: Verdict; signals: Signal[] };

export interface DateParts { y: number; m: number; d: number; n: number }

export type Spend = Record<string, number>;

export interface Summary {
  total: number; real: number; unclear: number; fake: number;
  spend: number | null; paid: number; paid_real: number;
  per_inquiry: number | null; per_real: number | null; per_real_if_unclear_real: number | null;
}

export interface CostRow {
  source: string; total: number; real: number; unclear: number; fake: number; spend: number | null;
  per_inquiry: number | null; per_real: number | null; per_real_if_unclear_real: number | null;
}

export const RUBRIC: ReadonlyArray<readonly [SignalKey, number, string, string]> = [
  ['disposable_email', 3, 'Throwaway email address', 'The email uses a known disposable inbox service (for example mailinator or yopmail).'],
  ['phone_in_words', 3, 'Phone number spelled out in words', 'A phone number written as words is a common way to dodge platform filters.'],
  ['payment_scam', 3, 'Payment or personal-details request', 'Mentions cheques, overpayment, paying another vendor from your fee, or asks for your bank or home details.'],
  ['off_platform', 3, 'Pushes the chat off the platform', 'Asks to move to WhatsApp, Telegram or a text thread before any real detail is shared.'],
  ['software_request', 3, 'Asks you to install software', "Asks you to download an app or a 'secure meeting' tool, a known way to get malware onto vendors' computers."],
  ['duplicate_text', 3, 'Same text as another inquiry', 'The message is nearly identical to another inquiry in this batch under a different name.'],
  ['wrong_category', 2, "Asks for services you don't offer", "Asks about things another kind of vendor provides (for example catering or 'your venue' sent to a photographer)."],
  ['date_in_past', 2, 'Wedding date already passed', 'The wedding date is before the date the inquiry arrived. Sometimes a typo, so check before discarding.'],
  ['date_mismatch', 2, "Dates don't match", 'The month in the message is different from the date in the form.'],
  ['money_bait', 2, "Money is 'no object'", 'Says budget is no issue or offers to pay everything up front before asking anything about you.'],
  ['no_contact', 2, 'No way to contact them', 'No email and no phone number.'],
  ['missing_most', 2, 'Missing most details', 'Three or more of date, location, guest count and budget are blank.'],
  ['missing_some', 1, 'Missing some details', 'Two of date, location, guest count and budget are blank.'],
  ['generic_greeting', 1, 'Generic greeting', "Opens with 'Hello Photographer', 'Dear vendor', 'Hello dear', 'Greetings' or similar."],
  ['template_phrasing', 1, 'Template phrasing', "Uses stock phrases common in mass inquiries, such as 'kindly get back to me with your price' or 'reply me'."],
  ['numeric_email', 1, 'Email with a long number string', 'The email address contains four or more digits in a row, common in accounts created in bulk. Plenty of real people have these too, so it is a light signal.'],
  ['very_short', 1, 'Very short', 'Fewer than 15 words.'],
  ['out_of_area', 1, 'Outside your service area', 'The wedding location is outside the states you serve. Destination weddings are real, so this is a light signal.'],
  ['names_vendor', -2, 'Uses your name', 'Addresses you by name, which bulk senders rarely do.'],
  ['specific_reference', -1, 'Specific, checkable detail', 'Names a venue, mentions your blog, gallery or Instagram, or says who referred them.'],
  ['complete_details', -1, 'All the basics filled in', 'Date, location, guest count and budget are all present.'],
];
const WEIGHTS = {} as Record<SignalKey, number>;
const LABELS = {} as Record<SignalKey, string>;
RUBRIC.forEach((r) => { WEIGHTS[r[0]] = r[1]; LABELS[r[0]] = r[2]; });
export const FAKE_AT = 4;
export const REAL_AT = 0;

const DISPOSABLE = ['mailinator.com', 'yopmail.com', 'guerrillamail.com', 'guerrillamail.net',
  'sharklasers.com', 'grr.la', '10minutemail.com', 'temp-mail.org',
  'tempmail.com', 'tempmail.net', 'throwawaymail.com', 'getnada.com',
  'dispostable.com', 'maildrop.cc', 'trashmail.com', 'fakeinbox.com',
  'mintemail.com', 'emailondeck.com', 'mohmal.com', 'burnermail.io',
  'spamgourmet.com', 'mailnesia.com', 'mytemp.email', 'tempr.email',
  'discard.email', 'moakt.com', 'inboxkitten.com'];

// Python's re.ASCII \s
const WS = '[ \\t\\n\\r\\f\\v]';
const NW = '(zero|oh|one|two|three|four|five|six|seven|eight|nine)';
const PHONE_IN_WORDS = new RegExp('\\b' + NW + '(?:[ \\t\\n\\r\\f\\v,\\-]+' + NW + '\\b){6,}', 'i');

const GENERIC_OPENERS = ['hello photographer', 'hi photographer', 'dear photographer', 'hello vendor',
  'dear vendor', 'dear sir', 'dear madam', 'hello dear', 'hi dear', 'greetings',
  'good day', 'hello dj', 'dear dj', 'hello planner', 'dear planner'];
const TEMPLATE_PHRASES = ['kindly', 'reply me', 'get back to me with your price', 'your service for',
  'how much is your service', 'need your service'];
const MONEY_BAIT = ['money is not a problem', 'money is no object', 'budget is not an issue',
  'budget is no issue', 'price is not a problem', 'cost is not an issue',
  'pay everything up front', 'pay everything upfront', 'pay in full up front',
  'pay in full upfront', 'no budget limit'];
const PAYMENT_SCAM = ['certified check', "cashier's check", 'cashiers check', 'certified cheque',
  'pay the florist', 'plus the florist', 'plus extra', 'bank details',
  'routing number', 'account number', 'western union', 'money order',
  'send your full name, address', 'your home address'];
const OFF_PLATFORM = ['whatsapp', 'whats app', 'telegram', 'text me on', 'text me at',
  'google hangouts', 'signal app', 'wechat'];
const SOFTWARE_REQUEST = ['download the app', 'download our app', 'install the app', 'secure meeting',
  'download this software', 'install this software', 'special version of zoom'];
const SPECIFIC_REFERENCES = ['blog', 'gallery', 'instagram', 'your site', 'your website', 'portfolio',
  'recommended', 'referred', 'saw your', 'your work at'];
const OTHER_CATEGORY_WORDS: Record<string, string[]> = {
  photographer: ['your venue', 'catering', 'menu', 'per plate', 'florals',
    'flowers', 'tables and chairs', 'cake', 'bartend', 'dj '],
  venue: ['your photos', 'photo package', 'engagement session', 'dj package',
    'your playlist', 'florals'],
  dj: ['your venue', 'catering', 'per plate', 'photo package',
    'engagement session', 'florals'],
  planner: ['photo package', 'engagement session', 'per plate', 'dj package'],
};

export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December'];
const MONTH_NUM: Record<string, number> = {};
MONTHS.forEach((m, i) => { MONTH_NUM[m.toLowerCase()] = i + 1; MONTH_NUM[m.slice(0, 3).toLowerCase()] = i + 1; });
MONTH_NUM.sept = 9;

function firstIn(list: string[], low: string): string | null {
  for (let i = 0; i < list.length; i++) if (low.indexOf(list[i]) !== -1) return list[i];
  return null;
}
function has(o: object, k: string): boolean { return Object.prototype.hasOwnProperty.call(o, k); }

/* ---------- dates ---------- */
const WEEKDAY = new RegExp('^(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\\.?,?' + WS + '+', 'i');
const D_ISO = /^(\d{4})-(\d{1,2})-(\d{1,2})$/;
const D_US = /^(\d{1,2})\/(\d{1,2})\/(\d{4}|\d{2})$/;
const D_MDY = new RegExp('^([A-Za-z]+)\\.?' + WS + '+(\\d{1,2})(?:st|nd|rd|th)?,?' + WS + '+(\\d{4})$', 'i');
const D_DMY = new RegExp('^(\\d{1,2})(?:st|nd|rd|th)?' + WS + '+([A-Za-z]+)\\.?,?' + WS + '+(\\d{4})$', 'i');
const D_TIME = new RegExp('^(.*?)(?:,?' + WS + '+(?:at' + WS + '+)?|T)(\\d{1,2}):(\\d{2})(?::(\\d{2}))?' + WS + '*(?:[ap]\\.?m\\.?)?(?:' + WS + '+(?:[A-Za-z]{2,5}|[+\\-]\\d{2}:?\\d{2}|\\([^)]*\\)))*$', 'i');

function ymd(y: number, m: number, d: number): DateParts | null {
  if (y < 1 || y > 9999 || m < 1 || m > 12 || d < 1) return null;
  const dim = [31, (y % 4 === 0 && (y % 100 !== 0 || y % 400 === 0)) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (d > dim[m - 1]) return null;
  return { y, m, d, n: y * 10000 + m * 100 + d };
}
export function parseDate(s: string | null | undefined): DateParts | null {
  s = (s || '').trim().replace(WEEKDAY, '');
  if (!s) return null;
  let m = D_ISO.exec(s);
  if (m) return ymd(+m[1], +m[2], +m[3]);
  m = D_US.exec(s);
  if (m) {
    let y = +m[3];
    if (m[3].length === 2) y += y < 69 ? 2000 : 1900;
    return ymd(y, +m[1], +m[2]);
  }
  m = D_MDY.exec(s);
  if (m && has(MONTH_NUM, m[1].toLowerCase())) return ymd(+m[3], MONTH_NUM[m[1].toLowerCase()], +m[2]);
  m = D_DMY.exec(s);
  if (m && has(MONTH_NUM, m[2].toLowerCase())) return ymd(+m[3], MONTH_NUM[m[2].toLowerCase()], +m[1]);
  return null;
}
export function parseReceived(s: string | null | undefined): DateParts | null {
  s = (s || '').trim();
  const m = D_TIME.exec(s);
  return parseDate(m ? m[1] : s);
}
function monthsMentioned(text: string): number[] {
  const found: number[] = [];
  MONTHS.forEach((m, i) => {
    if (m === 'May') {
      if (new RegExp('\\bMay' + WS + '+\\d{1,2}\\b').test(text)) found.push(i + 1);
    } else if (new RegExp('\\b' + m + '\\b', 'i').test(text)) found.push(i + 1);
  });
  return found;
}
function shingles(text: string): Set<string> {
  const words = text.toLowerCase().match(/[a-z']+/g) || [];
  const out = new Set<string>();
  for (let i = 0; i < Math.max(0, words.length - 3 + 1); i++) out.add(words.slice(i, i + 3).join(' '));
  return out;
}
function jaccard(a: Set<string>, b: Set<string>): number {
  if (!a.size || !b.size) return 0;
  let inter = 0;
  a.forEach((x) => { if (b.has(x)) inter++; });
  return inter / (a.size + b.size - inter);
}

/* ---------- input ---------- */
export const FIELDS: readonly Field[] = ['id', 'received_at', 'source', 'name', 'email', 'phone',
  'wedding_date', 'location', 'guest_count', 'budget', 'message'];
type RawKey = Field | '_first' | '_last';
type Raw = Partial<Record<RawKey, string>>;
const KEY_ALIASES: Record<string, RawKey> = {
  'id': 'id', 'received at': 'received_at', 'received': 'received_at',
  'date received': 'received_at', 'received date': 'received_at', 'sent': 'received_at',
  'sent at': 'received_at', 'submitted': 'received_at', 'submitted at': 'received_at',
  'inquiry date': 'received_at', 'created': 'received_at', 'created at': 'received_at',
  'source': 'source', 'platform': 'source', 'lead source': 'source', 'via': 'source',
  'name': 'name', 'from': 'name', 'full name': 'name', 'couple': 'name',
  'contact name': 'name', 'client name': 'name', 'client': 'name',
  'first name': '_first', 'last name': '_last',
  'email': 'email', 'email address': 'email', 'e mail': 'email',
  'phone': 'phone', 'phone number': 'phone', 'mobile': 'phone', 'cell': 'phone',
  'tel': 'phone', 'telephone': 'phone',
  'wedding date': 'wedding_date', 'date': 'wedding_date', 'event date': 'wedding_date',
  'location': 'location', 'venue': 'location', 'city': 'location',
  'wedding location': 'location', 'event location': 'location',
  'guest count': 'guest_count', 'guests': 'guest_count', 'number of guests': 'guest_count',
  'estimated guests': 'guest_count', 'headcount': 'guest_count',
  'budget': 'budget', 'estimated budget': 'budget',
  'message': 'message', 'inquiry': 'message', 'comments': 'message', 'notes': 'message',
  'details': 'message', 'body': 'message',
};
const START_FIELDS: Record<string, 1> = { id: 1, received_at: 1, source: 1, name: 1 };
const SEPARATOR = /^\s*(?:-{3,}|={3,}|\*{3,}|_{3,}|-*\s*(?:forwarded message|original message)\s*-*|begin forwarded message:?)\s*$/i;
const FORWARD = /forwarded message|original message/i;
const PLATFORMS = ['The Knot', 'WeddingWire', 'Zola', 'Here Comes The Guide', 'Thumbtack'];
const KEYLINE = /^\s*([A-Za-z][A-Za-z _\-]{0,30}?)\s*:\s*(.*)$/;
const EMAIL_RE = /[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/;
const PHONE_RE = /(?:^|[^\d])((?:\+?1[ \t\n\r\f\v.\-]?)?\(?\d{3}\)?[ \t\n\r\f\v.\-]?\d{3}[ \t\n\r\f\v.\-]?\d{4})(?!\d)/;

function normalize(raw: string): string {
  raw = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').replace(/ /g, ' ').replace(/[​‌‍﻿]/g, '');
  // quoted replies ("> text") lose their quote markers
  return raw.replace(/^[ \t]*>+[ \t]?/gm, '');
}
function canonKey(key: string): string {
  return key.toLowerCase().replace(/[_\-]+/g, ' ').replace(/\s+/g, ' ').trim();
}
function fieldFor(key: string): RawKey | null {
  const k = canonKey(key);
  if (has(KEY_ALIASES, k)) return KEY_ALIASES[k];
  const u = k.replace(/ /g, '_');
  return (FIELDS as readonly string[]).indexOf(u) !== -1 ? (u as Field) : null;
}
export function canonSource(s: string | null | undefined): string {
  s = (s || '').trim();
  const k = s.toLowerCase().replace(/[^a-z0-9]/g, '');
  if (!k) return '';
  if (k.indexOf('theknot') !== -1 || k === 'knot') return 'The Knot';
  if (k.indexOf('weddingwire') !== -1) return 'WeddingWire';
  if (k.indexOf('zola') !== -1) return 'Zola';
  if (k.indexOf('herecomestheguide') !== -1) return 'Here Comes The Guide';
  if (k.indexOf('thumbtack') !== -1) return 'Thumbtack';
  if (k.indexOf('website') !== -1 || k.indexOf('contactform') !== -1 || k === 'site' || k === 'form' || k === 'webform') return 'Website form';
  return s;
}
function finishRow(raw: Raw, context: string, labelled?: boolean): Row | null {
  const first = raw._first || '', last = raw._last || '';
  const row = {} as Row;
  FIELDS.forEach((k) => { row[k] = (raw[k] || '').trim(); });
  if (!row.name && (first || last)) row.name = (first.trim() + ' ' + last.trim()).trim();
  const any = FIELDS.some((k) => k !== 'id' && row[k]);
  if (!row.message && !any) return null;
  const hay = row.message + '\n' + context;
  let m: RegExpExecArray | null;
  if (!row.email) { m = EMAIL_RE.exec(hay); if (m) row.email = m[0]; }
  if (!row.phone) { m = PHONE_RE.exec(hay); if (m) row.phone = m[1].trim(); }
  row.source = canonSource(row.source);
  if (!row.source) {
    const low = hay.toLowerCase();
    if (low.indexOf('the knot') !== -1 || low.indexOf('theknot') !== -1) row.source = 'The Knot';
    else if (low.indexOf('weddingwire') !== -1) row.source = 'WeddingWire';
  }
  row.labelled = labelled !== false;
  return row;
}
function parseCsvRecords(text: string, delim: string): string[][] {
  const records: string[][] = [];
  let field = '', rec: string[] = [], q = false;
  const n = text.length;
  for (let i = 0; i < n; i++) {
    const c = text[i];
    if (q) {
      if (c === '"') {
        if (i + 1 < n && text[i + 1] === '"') { field += '"'; i++; } else q = false;
      } else field += c;
    } else if (c === '"' && field === '') q = true;
    else if (c === delim) { rec.push(field); field = ''; }
    else if (c === '\n') { rec.push(field); records.push(rec); field = ''; rec = []; }
    else field += c;
  }
  if (field !== '' || rec.length) { rec.push(field); records.push(rec); }
  return records.filter((r) => r.some((x) => x.trim()));
}
function csvDelimiter(text: string): string | null {
  const lines = text.split('\n');
  let first = '';
  for (let i = 0; i < lines.length; i++) if (lines[i].trim()) { first = lines[i]; break; }
  const ds = ['\t', ','];
  for (let j = 0; j < ds.length; j++) {
    if (first.indexOf(ds[j]) !== -1) {
      const cells = parseCsvRecords(first, ds[j]);
      if (cells.length && cells[0].some((c) => fieldFor(c) === 'message')) return ds[j];
    }
  }
  return null;
}
function loadCsvText(text: string, delim?: string): Row[] {
  const records = parseCsvRecords(text, delim || ',');
  if (!records.length) return [];
  const keys = records[0].map((h) => fieldFor(h) || '');
  const rows: Row[] = [];
  for (let r = 1; r < records.length; r++) {
    const rec = records[r], raw: Raw = {};
    for (let i = 0; i < Math.min(keys.length, rec.length); i++) {
      const k = keys[i];
      if (k && !raw[k]) raw[k] = rec[i];
    }
    const row = finishRow(raw, '');
    if (!row) continue;
    row.id = row.id || String(rows.length + 1);
    rows.push(row);
  }
  return rows;
}
function headerKind(key: string, value: string): string | null {
  const k = canonKey(key);
  if (k === 'from') return value.indexOf('@') !== -1 ? 'from' : null;
  if (k === 'date') return D_TIME.test(value.trim()) ? 'date' : null;
  if (['sent', 'subject', 'to', 'cc', 'bcc', 'reply to'].indexOf(k) !== -1) return k;
  return null;
}
interface Cur {
  row: Raw;
  msg: string[] | null;
  text: string[];
  hdr: Partial<Record<'received_at' | 'name' | 'email' | 'source', string>>;
  subj: string[];
}
function newCur(): Cur { return { row: {}, msg: null, text: [], hdr: {}, subj: [] }; }
function parseBlock(lines: string[]): Row[] {
  const out: Row[] = [];
  let cur = newCur();
  function flush() {
    const row: Raw = Object.assign({}, cur.row);
    let context: string;
    if (cur.msg !== null) { row.message = cur.msg.join('\n').trim(); context = cur.text.join('\n'); }
    else { row.message = cur.text.join('\n').trim(); context = ''; }
    if (!(Object.keys(row) as RawKey[]).some((k) => row[k])) return; // only email headers
    (['received_at', 'name', 'email', 'source'] as const).forEach((f) => { if (!row[f] && cur.hdr[f]) row[f] = cur.hdr[f]; });
    const done = finishRow(row, [context].concat(cur.subj).join('\n'), Object.keys(cur.row).length > 0);
    if (done) out.push(done);
  }
  lines.forEach((line) => {
    const m = KEYLINE.exec(line);
    let inMsg = cur.msg !== null;
    const hk = m ? headerKind(m[1], m[2]) : null;
    if (m && hk && (!inMsg || ['from', 'date', 'sent', 'subject'].indexOf(hk) !== -1)) {
      const started = Object.keys(cur.row).length > 0 || cur.text.some((t) => t.trim());
      if (inMsg || (hk === 'from' && started)) { flush(); cur = newCur(); }
      const v = m[2].trim();
      if (hk === 'from') {
        const addr = EMAIL_RE.exec(v);
        const display = v.split('<')[0].trim().replace(/^["']+|["']+$/g, '').trim();
        let plat = display ? canonSource(display) : '';
        if (PLATFORMS.indexOf(plat) === -1 && addr) plat = canonSource(addr[0].split('@').pop());
        if (PLATFORMS.indexOf(plat) !== -1) cur.hdr.source = plat;
        else {
          if (display && display.indexOf('@') === -1) cur.hdr.name = display;
          if (addr) cur.hdr.email = addr[0];
        }
      } else if (hk === 'date' || hk === 'sent') cur.hdr.received_at = v;
      else if (hk === 'subject') cur.subj.push(v);
      return;
    }
    const f = m ? fieldFor(m[1]) : null;
    if (f && ((has(START_FIELDS, f) && (inMsg || cur.row[f])) || (f === 'message' && inMsg))) {
      flush();
      cur = newCur();
      inMsg = false;
    }
    if (m && f === 'message') cur.msg = [m[2]];
    else if (inMsg && cur.msg) cur.msg.push(line);
    else if (m && f) cur.row[f] = m[2].trim();
    else cur.text.push(line);
  });
  flush();
  return out;
}
function loadTextText(raw: string): Row[] {
  const lines = raw.split('\n');
  let blocks: string[][] = [[]];
  let hasSep = false, firstSep: string | null = null;
  lines.forEach((line) => {
    if (SEPARATOR.test(line)) { blocks.push([]); hasSep = true; if (firstSep === null) firstSep = line; } else blocks[blocks.length - 1].push(line);
  });
  if (firstSep !== null && FORWARD.test(firstSep)) {
    // a cover note above the first forwarded email ("FYI, three more") is not an inquiry
    const keyed = blocks[0].some((line) => { const m = KEYLINE.exec(line); return !!(m && (fieldFor(m[1]) || headerKind(m[1], m[2]))); });
    if (!keyed) blocks = blocks.slice(1);
  }
  const anyKey = lines.some((line) => { const m = KEYLINE.exec(line); return !!(m && fieldFor(m[1])); });
  if (!hasSep && !anyKey) {
    blocks = [];
    let chunk: string[] = [];
    lines.forEach((line) => {
      if (line.trim()) chunk.push(line);
      else if (chunk.length) { blocks.push(chunk); chunk = []; }
    });
    if (chunk.length) blocks.push(chunk);
  }
  const rows: Row[] = [];
  blocks.forEach((b) => {
    parseBlock(b).forEach((row) => { row.id = row.id || String(rows.length + 1); rows.push(row); });
  });
  return rows;
}
export function parse(raw: string, forceCsv?: boolean): Row[] {
  raw = normalize(raw || '');
  const delim = csvDelimiter(raw);
  if (delim || forceCsv) return loadCsvText(raw, delim || ',');
  return loadTextText(raw);
}

/* ---------- scoring ---------- */
function stateOf(location: string): string | null {
  const m = /,\s*([A-Z]{2})\s*$/.exec(location || '');
  return m ? m[1] : null;
}
function escRe(s: string): string { return s.replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&'); }

export function score(rows: Row[], vendorName?: string, category?: string, states?: string[]): Result[] {
  vendorName = vendorName || '';
  const st8 = states || [];
  const sh = rows.map((r) => shingles(r.message));
  const vendorRe = vendorName.trim() ? new RegExp('(^|[^A-Za-z0-9_])' + escRe(vendorName.trim()) + '(?![A-Za-z0-9_])', 'i') : null;
  return rows.map((r, idx) => {
    const msg = r.message, low = msg.toLowerCase(), hits: Array<[SignalKey, string | null]> = [];
    let p: string | null;
    const email = r.email.toLowerCase();
    const at = email.lastIndexOf('@');
    const domain = email.indexOf('@') !== -1 ? email.slice(at + 1) : '';
    if (DISPOSABLE.indexOf(domain) !== -1) hits.push(['disposable_email', domain]);
    if (PHONE_IN_WORDS.test(msg)) hits.push(['phone_in_words', null]);
    if ((p = firstIn(PAYMENT_SCAM, low))) hits.push(['payment_scam', p]);
    if ((p = firstIn(OFF_PLATFORM, low))) hits.push(['off_platform', p]);
    if ((p = firstIn(SOFTWARE_REQUEST, low))) hits.push(['software_request', p]);
    const local = email.indexOf('@') !== -1 ? email.split('@')[0] : '';
    if (/\d{4,}/.test(local)) hits.push(['numeric_email', null]);

    const dups: string[] = [];
    for (let j = 0; j < rows.length; j++) if (j !== idx && jaccard(sh[idx], sh[j]) >= 0.5) dups.push(rows[j].id);
    if (dups.length) hits.push(['duplicate_text', 'matches #' + dups.join(', #')]);

    const other = (category && has(OTHER_CATEGORY_WORDS, category) ? OTHER_CATEGORY_WORDS[category] : null) || [];
    const wrong = other.filter((w) => (low + ' ').indexOf(w) !== -1).map((w) => w.trim());
    if (wrong.length) hits.push(['wrong_category', wrong.join(', ')]);

    const wd = parseDate(r.wedding_date), rcv = parseReceived(r.received_at);
    if (wd && rcv && wd.n < rcv.n) hits.push(['date_in_past', r.wedding_date]);
    if (wd) {
      const mentioned = monthsMentioned(msg);
      if (mentioned.length && mentioned.indexOf(wd.m) === -1) {
        hits.push(['date_mismatch', 'form says ' + MONTHS[wd.m - 1] + ', message says ' +
          mentioned.slice().sort((a, b) => a - b).map((x) => MONTHS[x - 1]).join('/')]);
      }
    }
    const budgetLow = r.budget.toLowerCase();
    if (firstIn(MONEY_BAIT, low) || budgetLow === 'no limit' || budgetLow === 'unlimited' || budgetLow === 'no budget') hits.push(['money_bait', null]);
    const labelled = r.labelled !== false;
    if (labelled && !r.email && !r.phone) hits.push(['no_contact', null]);

    const missing = (['wedding_date', 'location', 'guest_count', 'budget'] as const).filter((b) => !r[b]);
    if (!labelled) { /* plain pasted message: the form fields were never there to check */ }
    else if (missing.length >= 3) hits.push(['missing_most', missing.map((m) => m.replace(/_/g, ' ')).join(', ')]);
    else if (missing.length === 2) hits.push(['missing_some', missing.map((m) => m.replace(/_/g, ' ')).join(', ')]);
    else if (!missing.length) hits.push(['complete_details', null]);

    const opener = low.trim().slice(0, 40);
    if (GENERIC_OPENERS.some((g) => opener.indexOf(g) === 0)) hits.push(['generic_greeting', null]);
    if ((p = firstIn(TEMPLATE_PHRASES, low))) hits.push(['template_phrasing', p]);
    if ((msg.match(/\S+/g) || []).length < 15) hits.push(['very_short', null]);

    const st = stateOf(r.location);
    if (st8.length && st && st8.indexOf(st) === -1) hits.push(['out_of_area', st]);
    if (vendorRe && vendorRe.test(msg)) hits.push(['names_vendor', null]);
    const namedPlace = (r.location || '').split(',').length - 1 >= 2;
    if (namedPlace || firstIn(SPECIFIC_REFERENCES, low)) hits.push(['specific_reference', null]);

    const total = hits.reduce((a, h) => a + WEIGHTS[h[0]], 0);
    const label: Verdict = total >= FAKE_AT ? 'Likely fake' : total <= REAL_AT ? 'Looks real' : 'Unclear';
    const out = {} as Result;
    FIELDS.forEach((k) => { out[k] = r[k]; });
    out.labelled = r.labelled !== false;
    out.score = total;
    out.label = label;
    out.signals = hits.map((h) => ({ signal: h[0], weight: WEIGHTS[h[0]], label: LABELS[h[0]], detail: h[1] }));
    return out;
  });
}

/* ---------- costs ---------- */
function srcKey(r: Row): string { return r.source || 'Unknown'; }
export function summary(results: Result[], spend?: Spend): Summary {
  const sp = spend || {};
  const keys = Object.keys(sp);
  const count = (rs: Result[], l: Verdict) => rs.filter((r) => r.label === l).length;
  const totalSpend = keys.length ? keys.reduce((a, k) => a + sp[k], 0) : null;
  const paid = results.filter((r) => keys.indexOf(srcKey(r)) !== -1);
  const paidReal = count(paid, 'Looks real'), paidUnclear = count(paid, 'Unclear');
  return {
    total: results.length, real: count(results, 'Looks real'), unclear: count(results, 'Unclear'), fake: count(results, 'Likely fake'),
    spend: totalSpend, paid: paid.length, paid_real: paidReal,
    per_inquiry: totalSpend !== null && paid.length ? totalSpend / paid.length : null,
    per_real: totalSpend !== null && paidReal ? totalSpend / paidReal : null,
    per_real_if_unclear_real: totalSpend !== null && paidUnclear ? totalSpend / (paidReal + paidUnclear) : null,
  };
}
export function costTable(results: Result[], spend?: Spend): CostRow[] {
  const sp = spend || {};
  const set: Record<string, 1> = {};
  results.forEach((r) => { set[srcKey(r)] = 1; });
  Object.keys(sp).forEach((k) => { set[k] = 1; });
  return Object.keys(set).sort().map((source) => {
    const rs = results.filter((r) => srcKey(r) === source);
    const real = rs.filter((r) => r.label === 'Looks real').length;
    const unclear = rs.filter((r) => r.label === 'Unclear').length;
    const fake = rs.filter((r) => r.label === 'Likely fake').length;
    const cost = has(sp, source) ? sp[source] : null;
    return {
      source, total: rs.length, real, unclear, fake, spend: cost,
      per_inquiry: cost !== null && rs.length ? cost / rs.length : null,
      per_real: cost !== null && real ? cost / real : null,
      per_real_if_unclear_real: cost !== null && (real + unclear) ? cost / (real + unclear) : null,
    };
  });
}
export function money(x: number | null | undefined): string {
  if (x === null || x === undefined) return 'n/a';
  const s = x.toFixed(2).split('.');
  return '$' + s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '.' + s[1];
}
export function money0(x: number | null | undefined): string {
  if (x === null || x === undefined) return 'n/a';
  return Number.isInteger(x) ? '$' + String(x).replace(/\B(?=(\d{3})+(?!\d))/g, ',') : money(x);
}
