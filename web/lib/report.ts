/* Report helpers shared by the in-browser audit and the sample report.
   Each mirrors the function of the same name in demo/score.py. */
import { MONTHS, parseDate, parseReceived, type Result, type Verdict } from './scorer';

export type Mark = 'real' | 'check' | 'fake';

export const VERDICT: Record<Verdict, Mark> = { 'Looks real': 'real', 'Unclear': 'check', 'Likely fake': 'fake' };
export const VERDICT_ORDER: Verdict[] = ['Looks real', 'Unclear', 'Likely fake'];
export const GROUP_TITLE: Record<Verdict, string> = {
  'Looks real': 'Circled: looks real',
  'Unclear': 'Question mark: unclear',
  'Likely fake': 'Crossed out: likely fake',
};
export const GROUP_NOTE: Record<Verdict, string> = {
  'Looks real': 'Reply to these first.',
  'Unclear': 'Worth a quick personal check before you spend time on a reply.',
  'Likely fake': 'Each one shows the signs that put it here. A real couple can trip a sign, so skim before you delete.',
};

const SHORT: Record<string, string> = {
  'The Knot': 'Knot', 'WeddingWire': 'WeddingWire', 'Website form': 'Website', 'Unknown': 'Not given', 'Here Comes The Guide': 'HCTG',
};

export function platformShort(s: string): string {
  const k = s || 'Unknown';
  return Object.prototype.hasOwnProperty.call(SHORT, k) ? SHORT[k] : k;
}
export function platformName(s: string): string {
  return (s || 'Unknown') === 'Unknown' ? 'Platform not given' : s;
}
export function shortName(name: string): string {
  const n = (name || '').trim();
  if (!n) return 'No name';
  const p = n.split(/\s+/);
  if (p.length > 2) return n.replace(/ and /, ' & ').split(/\s+/).slice(0, 3).join(' ');
  if (p.length === 2) return p[0] + ' ' + p[1][0] + '.';
  return p[0];
}
export function shortDate(s: string): string | null {
  const d = parseDate(s);
  return d ? MONTHS[d.m - 1].slice(0, 3) + ' ' + d.d + ', ' + d.y : null;
}
export function niceDate(s: string): string | null {
  const d = parseDate(s);
  return d ? MONTHS[d.m - 1] + ' ' + d.d + ', ' + d.y : null;
}
export function frameNo(r: Result, i: number): string {
  const id = String(r.id);
  return id.length <= 4 ? id : String(i + 1);
}
/** Cards within a verdict group: best first for real and unclear, worst first for likely fake. */
export function groupOrder(results: Result[], label: Verdict): Array<[number, Result]> {
  const g: Array<[number, Result]> = [];
  results.forEach((r, i) => { if (r.label === label) g.push([i, r]); });
  const rev = label === 'Likely fake';
  return g.sort((a, b) => {
    const sa = rev ? -a[1].score : a[1].score, sb = rev ? -b[1].score : b[1].score;
    if (sa !== sb) return sa - sb;
    return a[1].received_at < b[1].received_at ? -1 : a[1].received_at > b[1].received_at ? 1 : 0;
  });
}
/** The date range shown in the report header, from the received dates. */
export function period(results: Result[]): string {
  const ds = results.map((r) => parseReceived(r.received_at)).filter((d) => d !== null);
  if (!ds.length) return results.length + ' pasted inquiries';
  ds.sort((a, b) => a.n - b.n);
  const a = ds[0], b = ds[ds.length - 1];
  const M = (d: { m: number }) => MONTHS[d.m - 1].slice(0, 3);
  if (a.n === b.n) return a.d + ' ' + M(a) + ' ' + a.y;
  return a.d + ' ' + M(a) + (a.y !== b.y ? ' ' + a.y : '') + ' to ' + b.d + ' ' + M(b) + ' ' + b.y;
}
/** A spend box value as dollars, or null when blank or not a number. */
export function parseMoney(v: string): number | null {
  const s = (v || '').replace(/[$,\s]/g, '');
  if (!s) return null;
  const n = Number(s);
  return isFinite(n) && n >= 0 ? n : null;
}
/** Two-letter state codes from the "States you serve" box, de-duplicated, in the order typed. */
export function parseStates(v: string): string[] {
  const states = v.toUpperCase().split(/[\s,;/]+/).map((s) => s.trim()).filter((s) => /^[A-Z]{2}$/.test(s));
  return states.filter((s, i) => states.indexOf(s) === i);
}
/** The fixed first-reply template from score.py (draft_reply). Paragraphs, in order. */
export function draftReply(r: Result, vendorName: string): string[] {
  const first = r.name.trim() ? r.name.trim().split(/\s+/)[0] : 'there';
  const when = niceDate(r.wedding_date);
  const place = r.location ? r.location.split(',')[0].trim() : '';
  const lines = ['Hi ' + first + ','];
  let opener = 'Thanks for reaching out';
  if (when && place) opener += ' about your ' + when + ' wedding at ' + place + '.';
  else if (when) opener += ' about your ' + when + ' wedding.';
  else opener += '.';
  lines.push(opener + ' [Check your calendar and say whether the date is open.]');
  if (r.guest_count) lines.push('With around ' + r.guest_count + " guests, [one line on the coverage you'd suggest].");
  lines.push("I'd love to hear a little more about what you two have in mind. Would a 15 minute call this week suit you? " +
    '[Add two times that work for you.]');
  lines.push('Talk soon,\n' + (vendorName || '[Your name]'));
  return lines;
}
