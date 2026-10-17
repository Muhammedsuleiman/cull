// Renders site/og.png (1200 x 630) from the live hero. Needs Playwright: npm i playwright && npx playwright install chromium
// Run: node design/render_og.mjs
import { chromium } from 'playwright';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const KIT = join(dirname(fileURLToPath(import.meta.url)), '..');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1, colorScheme: 'light' });
  await p.goto('file://' + join(KIT, 'site', 'index.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: '.nav,.ctas,.ind,.lede,.hero .muted{display:none!important}.hero{padding:0!important;min-height:630px;align-items:center}.h1{font-size:68px!important}.wrap{max-width:1200px!important}' });
  await p.waitForTimeout(200);
  await p.screenshot({ path: join(KIT, 'site', 'og.png'), clip: { x: 0, y: 0, width: 1200, height: 630 } });
  await b.close();
})();
