// Parity check: the in-browser scorers must agree with demo/score.py.
//   web/lib/scorer.ts  the React site (the live one)
//   site/index.html    the superseded static site, kept for reference
// Run from anywhere: node demo/parity.mjs   (Node 22.18 or later, which loads .ts directly)
import { readFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import vm from 'node:vm';

const DEMO = dirname(fileURLToPath(import.meta.url));
const KIT = join(DEMO, '..');
const page = readFileSync(join(KIT, 'site', 'index.html'), 'utf8');
const between = (s, a, b) => { const i = s.indexOf(a), j = s.indexOf(b); if (i < 0 || j < 0) throw new Error('marker missing: ' + a); return s.slice(i + a.length, j); };

let failures = 0;
const fail = (msg) => { failures++; console.log('  FAIL ' + msg); };

// 1. same scorer code path the browser runs
const ctx = { console };
vm.createContext(ctx);
vm.runInContext(between(page, '/* CULL-SCORER:START */', '/* CULL-SCORER:END */'), ctx);
const SITE = ctx.CullScorer;
const WEB = await import(new URL('../web/lib/scorer.ts', import.meta.url).href);
const IMPLS = [['site/index.html', SITE], ['web/lib/scorer.ts', WEB]];

// 2. shared report CSS and embedded sample data have not drifted
const pyCss = execFileSync('python3', ['-c', 'import score,sys; sys.stdout.write(score.REPORT_CSS.strip())'], { cwd: DEMO, encoding: 'utf8' });
const pageCss = between(page, '/* REPORT-CSS:START */', '/* REPORT-CSS:END */').trim();
console.log('report CSS in page matches score.py: ' + (pyCss === pageCss ? 'yes' : 'NO'));
if (pyCss !== pageCss) fail('REPORT_CSS drifted');
const webCss = between(readFileSync(join(KIT, 'web', 'app', 'globals.css'), 'utf8'), '/* REPORT-CSS:START */', '/* REPORT-CSS:END */').trim();
console.log('report CSS in web/app/globals.css matches score.py: ' + (pyCss === webCss ? 'yes' : 'NO'));
if (pyCss !== webCss) fail('REPORT_CSS drifted in web/app/globals.css');
const sampleCsv = readFileSync(join(DEMO, 'sample_inquiries.csv'), 'utf8');
const embedded = page.match(/<script type="text\/plain" id="sample-csv">([\s\S]*?)<\/script>/)[1];
const sampleOk = embedded === sampleCsv;
console.log('embedded sample matches sample_inquiries.csv: ' + (sampleOk ? 'yes' : 'NO'));
if (!sampleOk) fail('embedded sample drifted');
const { SAMPLE_CSV } = await import(new URL('../web/lib/sample.ts', import.meta.url).href);
const webSampleOk = SAMPLE_CSV === sampleCsv;
console.log('web/lib/sample.ts matches sample_inquiries.csv: ' + (webSampleOk ? 'yes' : 'NO'));
if (!webSampleOk) fail('web sample drifted');

// 3. identical results on every fixture
const CASES = [
  ['sample_inquiries.csv', 'Dana', 'photographer', 'OH', ['The Knot=450', 'WeddingWire=129']],
  ['sample_paste.txt', 'Dana', 'photographer', '', []],
  ['fixtures/messy_forwarded.txt', 'Dana', 'photographer', 'OH', ['The Knot=450']],
  ['fixtures/messy_sheet_paste.txt', 'Dana', 'photographer', 'OH', ['The Knot=300', 'WeddingWire=129']],
  ['fixtures/messy_paragraphs.txt', 'Dana', 'photographer', 'OH', []],
  ['fixtures/messy_keyed_noseps.txt', '', 'venue', 'OH,KY', ['weddingwire=125.50']],
  ['fixtures/platform_export.csv', 'Dana', 'dj', 'OH', ['The Knot=$1,200', 'WeddingWire=0.125']],
];
const tmp = mkdtempSync(join(tmpdir(), 'cull-parity-'));
const near = (a, b) => (a === null && b === null) || (typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) < 1e-9);

for (const [file, name, cat, states, spendArgs] of CASES) {
  const out = join(tmp, 'r.json');
  const args = [join(DEMO, 'score.py'), join(DEMO, file), '--vendor-name', name, '--category', cat, '--states', states, '--json', out, '-o', join(tmp, 'r.html')];
  spendArgs.forEach((s) => args.push('--spend', s));
  execFileSync('python3', args, { encoding: 'utf8' });
  const py = JSON.parse(readFileSync(out, 'utf8'));

  const raw = readFileSync(join(DEMO, file), 'utf8');
  for (const [implName, C] of IMPLS) {
    const rows = C.parse(raw, file.toLowerCase().endsWith('.csv'));
    const st = states.split(',').map((s) => s.trim().toUpperCase()).filter(Boolean);
    const js = C.score(rows, name, cat, st);
    const spend = {};
    spendArgs.forEach((s) => { const [k, v] = s.split('='); spend[C.canonSource(k) || 'Unknown'] = parseFloat(v.trim().replace(/[$,]/g, '')); });
    const jsSum = C.summary(js, spend), jsPlat = C.costTable(js, spend);

    const before = failures;
    if (js.length !== py.results.length) fail(`${implName} ${file}: ${js.length} inquiries in JS, ${py.results.length} in Python`);
    py.results.forEach((p, i) => {
      const j = js[i];
      if (!j) return;
      for (const k of C.FIELDS) if (p[k] !== j[k]) fail(`${implName} ${file} #${p.id} field ${k}: py=${JSON.stringify(p[k])} js=${JSON.stringify(j[k])}`);
      if (p.labelled !== j.labelled) fail(`${implName} ${file} #${p.id} labelled: py=${p.labelled} js=${j.labelled}`);
      if (p.score !== j.score || p.label !== j.label) fail(`${implName} ${file} #${p.id} score/label: py=${p.score} ${p.label} js=${j.score} ${j.label}`);
      const ps = JSON.stringify(p.signals), jsS = JSON.stringify(j.signals);
      if (ps !== jsS) fail(`${implName} ${file} #${p.id} signals:\n    py=${ps}\n    js=${jsS}`);
    });
    for (const k of Object.keys(py.summary)) if (!near(py.summary[k], jsSum[k]) && py.summary[k] !== jsSum[k]) fail(`${implName} ${file} summary.${k}: py=${py.summary[k]} js=${jsSum[k]}`);
    for (const k of Object.keys(py.display)) if (py.display[k] !== C.money(jsSum[k])) fail(`${implName} ${file} money ${k}: py=${py.display[k]} js=${C.money(jsSum[k])}`);
    if (py.platforms.length !== jsPlat.length) fail(`${implName} ${file}: platform rows differ`);
    py.platforms.forEach((p, i) => { for (const k of Object.keys(p)) if (!near(p[k], jsPlat[i][k]) && p[k] !== jsPlat[i][k]) fail(`${implName} ${file} platform ${p.source}.${k}: py=${p[k]} js=${jsPlat[i][k]}`); });

    const c = { real: 0, unclear: 0, fake: 0 };
    js.forEach((r) => { c[r.label === 'Looks real' ? 'real' : r.label === 'Unclear' ? 'unclear' : 'fake']++; });
    console.log(`${failures === before ? 'PASS' : 'FAIL'}  ${implName.padEnd(18)} ${file}: ${js.length} inquiries (${c.real} real, ${c.unclear} unclear, ${c.fake} likely fake)` +
      (jsSum.per_real !== null ? `, ${C.money(jsSum.per_real)} per real lead` : ''));
  }
}
console.log(failures ? `\n${failures} difference(s)` : '\nPython, the static page and the React scorer agree on every case.');
process.exit(failures ? 1 : 0);
