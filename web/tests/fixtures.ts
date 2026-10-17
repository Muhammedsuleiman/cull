/* Shared fixture runner: scores each demo fixture with demo/score.py (the reference) and loads the
   superseded static page's scorer, so the TypeScript port can be compared with both. */
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import vm from 'node:vm';

export const KIT = join(__dirname, '..', '..');
export const DEMO = join(KIT, 'demo');

// [file, vendor name, category, states, spend args]. The same cases as demo/parity.mjs.
export const CASES: Array<[string, string, string, string, string[]]> = [
  ['sample_inquiries.csv', 'Dana', 'photographer', 'OH', ['The Knot=450', 'WeddingWire=129']],
  ['sample_paste.txt', 'Dana', 'photographer', '', []],
  ['fixtures/messy_forwarded.txt', 'Dana', 'photographer', 'OH', ['The Knot=450']],
  ['fixtures/messy_sheet_paste.txt', 'Dana', 'photographer', 'OH', ['The Knot=300', 'WeddingWire=129']],
  ['fixtures/messy_paragraphs.txt', 'Dana', 'photographer', 'OH', []],
  ['fixtures/messy_keyed_noseps.txt', '', 'venue', 'OH,KY', ['weddingwire=125.50']],
  ['fixtures/platform_export.csv', 'Dana', 'dj', 'OH', ['The Knot=$1,200', 'WeddingWire=0.125']],
];

const tmp = mkdtempSync(join(tmpdir(), 'cull-vitest-'));

/** Runs score.py and returns its --json output. */
export function runPython(file: string, name: string, cat: string, states: string, spendArgs: string[], extra: string[] = []) {
  const out = join(tmp, file.replace(/\W+/g, '_') + '.json');
  const html = join(tmp, file.replace(/\W+/g, '_') + '.html');
  const args = [join(DEMO, 'score.py'), join(DEMO, file), '--vendor-name', name, '--category', cat, '--states', states, '--json', out, '-o', html, ...extra];
  spendArgs.forEach((s) => args.push('--spend', s));
  execFileSync('python3', args, { encoding: 'utf8' });
  return { json: JSON.parse(readFileSync(out, 'utf8')), html: readFileSync(html, 'utf8') };
}

/** The CullScorer object from site/index.html, run the way the browser runs it. */
export function loadSiteScorer() {
  const page = readFileSync(join(KIT, 'site', 'index.html'), 'utf8');
  const a = '/* CULL-SCORER:START */', b = '/* CULL-SCORER:END */';
  const code = page.slice(page.indexOf(a) + a.length, page.indexOf(b));
  const ctx: Record<string, unknown> = {};
  vm.createContext(ctx);
  vm.runInContext(code, ctx);
  return ctx.CullScorer as typeof import('../lib/scorer');
}

export function spendFrom(args: string[], canon: (s: string) => string): Record<string, number> {
  const spend: Record<string, number> = {};
  args.forEach((s) => { const [k, v] = s.split('='); spend[canon(k) || 'Unknown'] = parseFloat(v.trim().replace(/[$,]/g, '')); });
  return spend;
}
