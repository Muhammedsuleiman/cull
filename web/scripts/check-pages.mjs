// Page checks for the React site against the static reference in ../site.
//
//   1. Screenshots of every page at 390 px and 1440 px, light and dark, for the React site and the
//      static site, with a pixel diff of each pair (written to .checks/).
//   2. The free audit, driven every way a vendor can use it (sample button, paste, CSV upload, drag and
//      drop, spend boxes, "check another batch"): the result and status text must equal the static
//      page's, and the React page must make zero network requests while doing it.
//   3. axe-core with no violations, no horizontal overflow and no console errors on every React page.
//
// Usage: build with the placeholders set to their literal {{NAME}} text so the copy matches the static
// site, start the server, then run this (see README.md, "Checks"):
//   BASE=http://localhost:3123 node scripts/check-pages.mjs
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import AxeBuilder from '@axe-core/playwright';
import pixelmatch from 'pixelmatch';
import { chromium } from 'playwright';
import { PNG } from 'pngjs';

const WEB = join(dirname(fileURLToPath(import.meta.url)), '..');
const SITE = join(WEB, '..', 'site');
const DEMO = join(WEB, '..', 'demo');
const OUT = join(WEB, '.checks');
const BASE = (process.env.BASE || 'http://localhost:3123').replace(/\/$/, '');
mkdirSync(OUT, { recursive: true });

const PAGES = [
  { name: 'home', react: '/', site: 'index.html' },
  { name: 'home-audit', react: '/', site: 'index.html', audit: true },
  { name: 'sample', react: '/sample-audit', site: 'sample-audit.html' },
];
const WIDTHS = [390, 1440];
const SCHEMES = ['light', 'dark'];

let problems = 0;
const problem = (msg) => { problems++; console.log('  PROBLEM ' + msg); };
const siteUrl = (f) => pathToFileURL(join(SITE, f)).href;

const browser = await chromium.launch();

async function open(url, width, scheme, collect) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, deviceScaleFactor: 1, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  if (collect) {
    page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') collect.push(m.type() + ': ' + m.text()); });
    page.on('pageerror', (e) => collect.push('pageerror: ' + e.message));
  }
  const res = await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  return { ctx, page, res };
}

async function runSample(page) {
  await page.click('#try-sample');
  await page.waitForSelector('#result-h');
  await page.evaluate(() => document.fonts.ready);
}

function diff(a, b, file) {
  const A = PNG.sync.read(a), B = PNG.sync.read(b);
  const w = Math.min(A.width, B.width), h = Math.min(A.height, B.height);
  const crop = (img) => {
    const out = new PNG({ width: w, height: h });
    PNG.bitblt(img, out, 0, 0, w, h, 0, 0);
    return out;
  };
  const ca = crop(A), cb = crop(B), d = new PNG({ width: w, height: h });
  const n = pixelmatch(ca.data, cb.data, d.data, w, h, { threshold: 0.1 });
  writeFileSync(file, PNG.sync.write(d));
  return { pct: (100 * n) / (w * h), heights: [A.height, B.height], widths: [A.width, B.width] };
}

// ---------- 1 and 3: screenshots, diffs, axe, overflow, console ----------
console.log('Screenshots, diffs, accessibility and overflow');
const report = [];
for (const p of PAGES) {
  for (const width of WIDTHS) {
    for (const scheme of SCHEMES) {
      const tag = `${p.name}-${width}-${scheme}`;
      const logs = [];
      const r = await open(BASE + p.react, width, scheme, logs);
      const s = await open(siteUrl(p.site), width, scheme);
      if (p.audit) { await runSample(r.page); await runSample(s.page); }
      for (const pg of [r.page, s.page]) await pg.evaluate(() => window.scrollTo(0, 0));

      const overflow = await r.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 0) problem(`${tag}: horizontal overflow of ${overflow}px`);

      const axe = await new AxeBuilder({ page: r.page }).analyze();
      for (const v of axe.violations) problem(`${tag}: axe ${v.id} (${v.nodes.length}) ${v.help}`);

      const ra = await r.page.screenshot({ fullPage: true });
      const sa = await s.page.screenshot({ fullPage: true });
      writeFileSync(join(OUT, tag + '-react.png'), ra);
      writeFileSync(join(OUT, tag + '-site.png'), sa);
      const d = diff(ra, sa, join(OUT, tag + '-diff.png'));
      report.push({ tag, ...d });
      console.log(`  ${tag.padEnd(24)} diff ${d.pct.toFixed(3)}%  height react ${d.heights[0]} / site ${d.heights[1]}`);
      if (d.widths[0] !== d.widths[1]) problem(`${tag}: page widths differ ${d.widths}`);

      for (const l of logs) problem(`${tag}: console ${l}`);
      await r.ctx.close(); await s.ctx.close();
    }
  }
}

// the not-found page has no static counterpart: accessibility, overflow and console only
for (const width of WIDTHS) for (const scheme of SCHEMES) {
  const logs = [];
  const r = await open(BASE + '/no-such-page', width, scheme, logs);
  if (r.res.status() !== 404) problem(`404 page returned ${r.res.status()}`);
  const overflow = await r.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  if (overflow > 0) problem(`not-found-${width}-${scheme}: horizontal overflow ${overflow}px`);
  const axe = await new AxeBuilder({ page: r.page }).analyze();
  for (const v of axe.violations) problem(`not-found-${width}-${scheme}: axe ${v.id} ${v.help}`);
  writeFileSync(join(OUT, `not-found-${width}-${scheme}-react.png`), await r.page.screenshot({ fullPage: true }));
  for (const l of logs.filter((l) => !/404/.test(l))) problem(`not-found: console ${l}`);
  await r.ctx.close();
}
writeFileSync(join(OUT, 'diffs.json'), JSON.stringify(report, null, 2));

// ---------- 2: the audit, every way in, compared with the static page, with zero requests ----------
console.log('\nThe free audit: same results as the static page, no network');
const fixture = (f) => readFileSync(join(DEMO, f), 'utf8');

async function scenario(name, act) {
  const out = {};
  for (const which of ['react', 'site']) {
    const logs = [];
    const { ctx, page } = await open(which === 'react' ? BASE + '/' : siteUrl('index.html'), 1440, 'light', which === 'react' ? logs : null);
    const requests = [];
    page.on('request', (req) => requests.push(req.method() + ' ' + req.url()));
    await act(page);
    await page.waitForTimeout(150);
    out[which] = {
      status: (await page.textContent('#status')).trim(),
      statusErr: await page.evaluate(() => /err/.test(document.getElementById('status').className)),
      result: (await page.innerText('#result')).trim(),
      focused: await page.evaluate(() => document.activeElement && document.activeElement.id),
      paste: await page.inputValue('#paste'),
    };
    if (which === 'react') {
      const fonts = requests.filter((r) => /\.woff2?$/.test(r)); // a late font fetch from our own origin is not the audit sending data
      const other = requests.filter((r) => !fonts.includes(r));
      if (other.length) problem(`${name}: ${other.length} network request(s) during the audit: ${other.slice(0, 3).join(', ')}`);
      if (requests.some((r) => !r.includes(BASE.replace(/^https?:\/\//, '')))) problem(`${name}: request to another origin`);
      for (const l of logs) problem(`${name}: console ${l}`);
    }
    await ctx.close();
  }
  const same = JSON.stringify(out.react) === JSON.stringify(out.site);
  if (!same) {
    for (const k of Object.keys(out.react)) if (out.react[k] !== out.site[k]) problem(`${name}: ${k} differs\n    react: ${JSON.stringify(out.react[k]).slice(0, 300)}\n    site:  ${JSON.stringify(out.site[k]).slice(0, 300)}`);
  }
  const summary = out.react.status || '(no status)';
  console.log(`  ${same ? 'SAME' : 'DIFF'}  ${name.padEnd(34)} ${summary.slice(0, 90)}`);
}

async function settings(page, name, cat, states) {
  await page.fill('#vname', name);
  await page.selectOption('#cat', cat);
  await page.fill('#states', states);
}

await scenario('sample button', runSample);
await scenario('sample, then spend typed', async (page) => {
  await runSample(page);
  await page.fill('#spend-0', '1,200');
  await page.fill('#spend-1', '');
});
await scenario('sample, then check another batch', async (page) => {
  await runSample(page);
  await page.click('#again');
});
await scenario('empty submit', async (page) => { await page.click('button[type=submit]'); });
await scenario('nothing recognisable', async (page) => { await page.fill('#paste', '   \n\n  '); await page.fill('#paste', ':::'); await page.click('button[type=submit]'); });
for (const [f, name, cat, states] of [
  ['sample_paste.txt', 'Dana', 'photographer', ''],
  ['fixtures/messy_forwarded.txt', 'Dana', 'photographer', 'OH'],
  ['fixtures/messy_sheet_paste.txt', 'Dana', 'photographer', 'OH'],
  ['fixtures/messy_paragraphs.txt', 'Dana', 'photographer', 'OH'],
  ['fixtures/messy_keyed_noseps.txt', '', 'venue', 'OH, KY'],
]) {
  await scenario('paste ' + f, async (page) => {
    await settings(page, name, cat, states);
    await page.fill('#paste', fixture(f));
    await page.click('button[type=submit]');
    await page.waitForSelector('#result-h');
    await page.fill('#spend-0', '450');
  });
}
for (const f of ['fixtures/platform_export.csv', 'sample_inquiries.csv']) {
  await scenario('upload ' + f, async (page) => {
    await settings(page, 'Dana', 'dj', 'OH');
    await page.setInputFiles('#file', join(DEMO, f));
    await page.waitForSelector('#result-h');
  });
}
await scenario('drag and drop a .txt', async (page) => {
  await settings(page, 'Dana', 'photographer', 'OH');
  await page.evaluate((text) => {
    const dt = new DataTransfer();
    dt.items.add(new File([text], 'inquiries.txt', { type: 'text/plain' }));
    const el = document.getElementById('paste');
    el.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }));
    el.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
  }, fixture('fixtures/messy_forwarded.txt'));
  await page.waitForSelector('#result-h');
});

// ---------- headers ----------
const res = await fetch(BASE + '/');
const csp = res.headers.get('content-security-policy') || '';
console.log('\nContent-Security-Policy: ' + csp);
for (const need of ["connect-src 'none'", "form-action 'none'", "default-src 'none'", "frame-ancestors 'none'", "base-uri 'none'"]) {
  if (!csp.includes(need)) problem('CSP is missing ' + need);
}
for (const h of ['x-content-type-options', 'referrer-policy', 'permissions-policy', 'x-frame-options']) if (!res.headers.get(h)) problem('missing header ' + h);
const redirect = await fetch(BASE + '/sample', { redirect: 'manual' });
if (!String(redirect.headers.get('location')).endsWith('/sample-audit')) problem('/sample does not redirect to /sample-audit');

await browser.close();
console.log(problems ? `\n${problems} problem(s). Screenshots and diffs are in .checks/` : '\nNo problems. Screenshots and diffs are in .checks/');
process.exit(problems ? 1 : 0);
