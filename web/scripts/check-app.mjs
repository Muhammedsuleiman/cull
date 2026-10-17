// End-to-end check of the member app, offline: a real browser signs up by magic link, a signed Stripe webhook
// (fixture payload) unlocks the account, the 30 sample inquiries arrive as simulated Postmark emails, and the
// contact sheet, forwarding, settings and admin pages are checked at 390 and 1440 px, light and dark, with
// axe-core, no horizontal overflow and no console errors or CSP violations.
//
// Needs the API (EMAIL_PROVIDER=file, CULL_STRIPE_WEBHOOK_SECRET=whsec_dev, CULL_ADMIN_EMAILS=admin@example.com)
// and the built site (API_ORIGIN pointing at it) running. See api/README.md, "Run the whole flow locally".
//   BASE=http://localhost:3123 API=http://127.0.0.1:8123 OUTBOX=../api/outbox node scripts/check-app.mjs
import { createHmac } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import AxeBuilder from '@axe-core/playwright';
import { chromium } from 'playwright';

const WEB = join(dirname(fileURLToPath(import.meta.url)), '..');
const BASE = (process.env.BASE || 'http://localhost:3123').replace(/\/$/, '');
const API = (process.env.API || 'http://127.0.0.1:8123').replace(/\/$/, '');
const OUTBOX = process.env.OUTBOX || join(WEB, '..', 'api', 'outbox');
const SECRET = process.env.WEBHOOK_SECRET || 'whsec_dev';
const OUT = join(WEB, '.checks', 'app');
mkdirSync(OUT, { recursive: true });

let failures = 0;
const RUN = Date.now().toString(36);  // fresh vendor and Stripe ids each run, so the check can be repeated
const VENDOR = `dana-${RUN}@example.com`;
const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) failures++; };

function latestLink(to) {
  const files = readdirSync(OUTBOX).filter((f) => f.includes('magic_link') && f.includes(to.replace(/[^a-z0-9]+/g, '-'))).sort();
  const eml = readFileSync(join(OUTBOX, files[files.length - 1]), 'utf8')
    .replace(/=\r?\n/g, '').replace(/=([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));  // quoted-printable
  return eml.match(/https?:\/\/[^\s"<]+\/login\/verify\?token=[A-Za-z0-9_\-]+/)[0];
}

async function signIn(page, email, start) {
  await page.goto(BASE + start);
  await page.waitForLoadState('networkidle');
  await page.fill('#email', email);
  await page.click('button[type=submit]');
  await page.getByText('Check your email').waitFor();
  await page.goto(latestLink(email).replace(/^https?:\/\/[^/]+/, BASE));
  await page.waitForLoadState('networkidle');
  await page.click('text=Sign in to Cull');
  await page.waitForURL(/\/dashboard/);
}

async function stripe(event) {
  const body = JSON.stringify(event);
  const t = Math.floor(Date.now() / 1000);
  const sig = createHmac('sha256', SECRET).update(`${t}.${body}`).digest('hex');
  const r = await fetch(API + '/cull/stripe/webhook', { method: 'POST', body, headers: { 'content-type': 'application/json', 'stripe-signature': `t=${t},v1=${sig}` } });
  return r.json();
}

async function audit(page, name) {
  for (const [w, h] of [[1440, 1000], [390, 844]]) {
    for (const scheme of ['light', 'dark']) {
      await page.setViewportSize({ width: w, height: h });
      await page.emulateMedia({ colorScheme: scheme });
      await page.waitForTimeout(100);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      ok(over <= 0, `${name} ${w}px ${scheme}: no horizontal overflow (${over})`);
      await page.screenshot({ path: join(OUT, `${name}-${w}-${scheme}.png`), fullPage: true });
    }
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.emulateMedia({ colorScheme: 'light' });
  const axe = await new AxeBuilder({ page }).analyze();
  ok(axe.violations.length === 0, `${name}: axe-core ${axe.violations.length} violations ${axe.violations.map((v) => v.id + ' ' + v.nodes.length).join(', ')}`);
}

const browser = await chromium.launch();
const ctx = await browser.newContext({ permissions: ['clipboard-read', 'clipboard-write'] });
const page = await ctx.newPage();
const problems = [];
page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()); });
page.on('pageerror', (e) => problems.push(String(e)));

// 1. the landing page joins through the app
await page.goto(BASE + '/');
ok(await page.locator('#founding a.btn').getAttribute('href') === '/login?plan=founding', 'founding button goes to sign-up');
const landing = await page.content();
ok(!landing.includes('LAUNCH_DATE') && !/isn.t live by/.test(landing), 'no launch-date refund on the landing page');

// 2. sign up by magic link
await signIn(page, VENDOR, '/login?plan=founding');
ok(page.url().includes('/dashboard?join=1'), 'magic link lands on the dashboard');
ok(await page.getByText('Pay $39 a month with Stripe').isVisible(), 'not a member yet: founding card shown');
await audit(page, 'dashboard-join');

// 3. settings
await page.goto(BASE + '/settings');
await page.fill('#bn', 'Dana Reyes Photography');
await page.fill('#fn', 'Dana');
await page.fill('#st', 'OH');
await page.fill('#pk', 'Full day, 8 hours: $3,800. Engagement session: $450.');
await page.fill('#so', 'Talk soon,\nDana');
await page.click('text=Save settings');
await page.getByText('Saved.').waitFor();
ok(true, 'settings saved');
await audit(page, 'settings');

// 4. Stripe webhooks (fixture payloads, signed) unlock the account
const me = await (await page.request.get(BASE + '/api/me')).json();
const acc = me.account.id;
const now = Math.floor(Date.now() / 1000);
const r1 = await stripe({ id: 'evt_cs_' + RUN, type: 'checkout.session.completed', created: now, data: { object: {
  id: 'cs_app', object: 'checkout.session', mode: 'subscription', payment_status: 'paid', client_reference_id: acc,
  customer: 'cus_' + RUN, subscription: 'sub_' + RUN, customer_details: { email: VENDOR },
  metadata: { account_id: acc, product: 'cull', plan: 'founding' } } } });
const r2 = await stripe({ id: 'evt_sub_' + RUN, type: 'customer.subscription.created', created: now + 1, data: { object: {
  id: 'sub_' + RUN, object: 'subscription', customer: 'cus_' + RUN, status: 'active', cancel_at_period_end: false,
  metadata: { account_id: acc, product: 'cull' },
  items: { data: [{ price: { id: 'price_1URLpmItIqiu5PpOYwDGfd6u' }, current_period_end: now + 30 * 86400 }] } } } });
ok(r1.result === 'done' && r2.result === 'done', 'Stripe webhooks accepted');
await page.request.put(BASE + '/api/spend', { data: { spend: { 'The Knot': 450, WeddingWire: 129 } } });

// 5. the 30 sample inquiries arrive by email
execFileSync('uv', ['run', 'python', 'scripts/simulate_inbound.py', '--api', API, '--to', me.account.forwarding_address, '--sample'],
  { cwd: join(WEB, '..', 'api'), stdio: 'ignore' });
// the API answers each webhook at once and processes in the background: wait for all 30
for (let i = 0; i < 240; i++) {
  const [a, b] = await Promise.all(['2026-09', '2026-10'].map(async (m) => (await (await page.request.get(BASE + '/api/inquiries?month=' + m)).json()).inquiries.length));
  if (a + b >= 30) break;
  await page.waitForTimeout(250);
}

// 6. the contact sheet
await page.goto(BASE + '/dashboard?month=2026-09');
const frames = await page.locator('.frames .fr').count();
await page.goto(BASE + '/dashboard?month=2026-10');
const frames2 = await page.locator('.frames .fr').count();
ok(frames + frames2 === 30, `30 frames across the two months (${frames} + ${frames2})`);
await page.goto(BASE + '/dashboard?month=2026-09');
ok(await page.locator('.big .v').count() === 2, 'cost per inquiry and cost per real lead shown');
ok(await page.locator('.mailbox').count() > 0, 'reply drafts shown on real and unclear frames');
ok(!(await page.content()).includes('Pay $39 a month'), 'member: founding card gone');
await page.locator('.mailbox button').first().click();
ok(await page.getByText('Copied').first().waitFor({ timeout: 3000 }).then(() => true, () => false), 'copy draft button works');
await audit(page, 'dashboard');

// 7. forwarding instructions
await page.goto(BASE + '/setup');
ok((await page.content()).includes(me.account.forwarding_address), 'forwarding address on the set-up page');
await audit(page, 'setup');

// 8. admin view (separate session)
const admin = await browser.newContext();
const ap = await admin.newPage();
ap.on('console', (m) => { if (m.type() === 'error') problems.push('admin: ' + m.text()); });
await signIn(ap, 'admin@example.com', '/login');
await ap.goto(BASE + '/admin');
ok((await ap.content()).includes(VENDOR), 'admin sees the account');
await audit(ap, 'admin');
ok(problems.length === 0, 'no console errors or CSP violations' + (problems.length ? ': ' + problems.slice(0, 3).join(' | ') : ''));
const denied = await page.goto(BASE + '/admin');
ok(denied.status() === 404, 'non-admin gets a 404 on /admin');
await browser.close();
console.log(failures ? `\n${failures} failure(s). Screenshots in .checks/app/` : '\nAll app checks passed. Screenshots in .checks/app/');
process.exit(failures ? 1 : 0);
