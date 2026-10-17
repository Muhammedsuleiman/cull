// Runs web/lib/scorer.ts (the website's scorer) on a JSON job from stdin, for tests/test_scoring_parity.py.
// Node 22.18+ loads .ts directly, as demo/parity.mjs does.
import { readFileSync } from 'node:fs';
const job = JSON.parse(readFileSync(0, 'utf8'));
const C = await import(new URL('../../web/lib/scorer.ts', import.meta.url).href);
const rows = C.parse(job.raw, job.forceCsv);
const results = C.score(rows, job.name, job.category, job.states);
const spend = {};
for (const [k, v] of Object.entries(job.spend)) spend[C.canonSource(k) || 'Unknown'] = v;
const summary = C.summary(results, spend);
process.stdout.write(JSON.stringify({ results, summary, platforms: C.costTable(results, spend), money: C.money(summary.per_real) }));
