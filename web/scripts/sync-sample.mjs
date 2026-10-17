// Rewrites lib/sample.ts from demo/sample_inquiries.csv. Run after changing the sample data,
// then `npm run parity`.
import { readFileSync, writeFileSync } from 'node:fs';

const csv = readFileSync(new URL('../../demo/sample_inquiries.csv', import.meta.url), 'utf8');
const out = '/* The 30 invented sample inquiries. Must equal demo/sample_inquiries.csv byte for byte\n' +
  '   (checked by demo/parity.mjs and the Vitest suite). Regenerate with: npm run sync:sample */\n' +
  'export const SAMPLE_CSV: string =\n  ' + JSON.stringify(csv) + ';\n';
writeFileSync(new URL('../lib/sample.ts', import.meta.url), out);
console.log('lib/sample.ts updated (' + csv.length + ' characters)');
