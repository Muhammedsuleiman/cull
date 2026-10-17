import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { Report } from '@/components/Report';
import { parseMoney, parseStates, period, shortName } from '@/lib/report';
import { SAMPLE_CSV } from '@/lib/sample';
import { parse, score } from '@/lib/scorer';
import { DEMO, KIT, runPython } from './fixtures';

const between = (s: string, a: string, b: string) => { const i = s.indexOf(a) + a.length; return s.slice(i, s.indexOf(b, i)); };

describe('shared data and styles', () => {
  it('lib/sample.ts is demo/sample_inquiries.csv', () => {
    expect(SAMPLE_CSV).toBe(readFileSync(join(DEMO, 'sample_inquiries.csv'), 'utf8'));
  });
  it('the REPORT-CSS block in app/globals.css is REPORT_CSS from score.py', () => {
    const css = readFileSync(join(__dirname, '..', 'app', 'globals.css'), 'utf8');
    const score = readFileSync(join(DEMO, 'score.py'), 'utf8');
    expect(between(css, '/* REPORT-CSS:START */', '/* REPORT-CSS:END */').trim())
      .toBe(between(score, 'REPORT_CSS = r"""', '"""').trim());
  });
});

const pyMain = (html: string) => between(html, '<main class="wrap au">', '</main>').replace(/>\n</g, '><').trim()
  .replace(/&#9675;/g, '○').replace(/&#10005;/g, '✕')
  // React serialises empty SVG elements with a closing tag; the markup is otherwise the same
  .replace(/<(path|ellipse)([^>]*)\/>/g, '<$1$2></$1>');
// score.py writes a few apostrophes in literal copy unescaped; compare text, not entity spelling
const apos = (s: string) => s.replace(/&#x27;/g, "'");

describe('the sample report page', () => {
  // Same options as app/sample-audit/page.tsx
  const results = score(parse(SAMPLE_CSV, true), 'Dana', 'photographer', ['OH']);
  const react = renderToStaticMarkup(createElement(Report, {
    results, spend: { 'The Knot': 450, 'WeddingWire': 129 },
    o: { variant: 'file', title: 'Sample lead audit', vendorLabel: 'Dana Reyes Photography (fictional)', category: 'photographer',
      states: ['OH'], period: '17 Sep to 16 Oct 2026 (30 days)', sample: true, drafts: 3, vendorName: 'Dana' },
  }));

  it('renders the same report markup as score.py --site-chrome', () => {
    const { html } = runPython('sample_inquiries.csv', 'Dana', 'photographer', 'OH', ['The Knot=450', 'WeddingWire=129'], [
      '--vendor-label', 'Dana Reyes Photography (fictional)', '--period', '17 Sep to 16 Oct 2026 (30 days)',
      '--title', 'Sample lead audit', '--sample', '--site-chrome',
    ]);
    expect(apos(react)).toBe(apos(pyMain(html)));
  });
  it('matches the report in the published site/sample-audit.html', () => {
    expect(apos(react)).toBe(apos(pyMain(readFileSync(join(KIT, 'site', 'sample-audit.html'), 'utf8'))));
  });
});

describe('report helpers', () => {
  it('shortens names the way the contact sheet does', () => {
    expect(['Megan Alvarez', 'Chris and Alex Romero', 'Cher', ''].map(shortName)).toEqual(['Megan A.', 'Chris & Alex', 'Cher', 'No name']);
  });
  it('reads spend boxes and states', () => {
    expect(['$1,200', ' 129 ', '', 'abc', '-5'].map(parseMoney)).toEqual([1200, 129, null, null, null]);
    expect(parseStates('oh, ky;OH  in/xyz')).toEqual(['OH', 'KY', 'IN']);
  });
  it('shows the arrival period', () => {
    const r = score(parse(SAMPLE_CSV, true), 'Dana', 'photographer', ['OH']);
    expect(period(r)).toBe('17 Sep to 16 Oct 2026');
  });
});
