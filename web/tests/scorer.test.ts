import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import * as T from '@/lib/scorer';
import { CASES, DEMO, loadSiteScorer, runPython, spendFrom } from './fixtures';

const SITE = loadSiteScorer();
const plain = <V>(v: V): V => JSON.parse(JSON.stringify(v));

describe.each(CASES)('parity on %s', (file, name, cat, states, spendArgs) => {
  const py = runPython(file, name, cat, states, spendArgs).json;
  const raw = readFileSync(join(DEMO, file), 'utf8');
  const csv = file.endsWith('.csv');
  const st = states.split(',').map((s) => s.trim().toUpperCase()).filter(Boolean);
  const results = T.score(T.parse(raw, csv), name, cat, st);
  const spend = spendFrom(spendArgs, T.canonSource);
  const sum = T.summary(results, spend);

  it('finds the same inquiries, fields, scores, verdicts and reasons as score.py', () => {
    expect(results.length).toBe(py.results.length);
    results.forEach((r, i) => {
      const p = py.results[i];
      for (const k of T.FIELDS) expect(r[k], `#${p.id} ${k}`).toBe(p[k]);
      expect(r.labelled).toBe(p.labelled);
      expect([r.score, r.label]).toEqual([p.score, p.label]);
      expect(plain(r.signals)).toEqual(p.signals);
    });
  });

  it('works out the same costs as score.py', () => {
    for (const k of Object.keys(py.summary)) {
      const v = (sum as unknown as Record<string, number | null>)[k];
      if (typeof py.summary[k] === 'number') expect(v).toBeCloseTo(py.summary[k], 9);
      else expect(v).toBe(py.summary[k]);
    }
    for (const k of Object.keys(py.display)) expect(T.money((sum as unknown as Record<string, number | null>)[k])).toBe(py.display[k]);
    const plat = T.costTable(results, spend);
    expect(plat.length).toBe(py.platforms.length);
    py.platforms.forEach((p: Record<string, unknown>, i: number) => {
      for (const k of Object.keys(p)) {
        const v = (plat[i] as unknown as Record<string, unknown>)[k];
        if (typeof p[k] === 'number') expect(v).toBeCloseTo(p[k] as number, 9);
        else expect(v).toBe(p[k]);
      }
    });
  });

  it('gives exactly what the static page scorer gives', () => {
    const site = SITE.score(SITE.parse(raw, csv), name, cat, st);
    expect(plain(results)).toEqual(plain(site));
    expect(plain(sum)).toEqual(plain(SITE.summary(site, spend)));
    expect(plain(T.costTable(results, spend))).toEqual(plain(SITE.costTable(site, spend)));
  });
});

describe('the sample roll', () => {
  it('is 13 look real, 4 unclear, 13 likely fake, $19.30 struck through and $44.54 ringed', () => {
    const r = T.score(T.parse(readFileSync(join(DEMO, 'sample_inquiries.csv'), 'utf8'), true), 'Dana', 'photographer', ['OH']);
    const s = T.summary(r, { 'The Knot': 450, 'WeddingWire': 129 });
    expect([s.real, s.unclear, s.fake]).toEqual([13, 4, 13]);
    expect(T.money(s.per_inquiry)).toBe('$19.30');
    expect(T.money(s.per_real)).toBe('$44.54');
    expect(T.money(s.per_real_if_unclear_real)).toBe('$34.06');
  });
});

describe('dates', () => {
  it.each([
    ['2027-06-12', 20270612], ['6/12/2027', 20270612], ['6/12/27', 20270612], ['June 12, 2027', 20270612],
    ['Jun 12 2027', 20270612], ['12 June 2027', 20270612], ['Saturday, June 12, 2027', 20270612], ['Sept 3rd, 2027', 20270903],
  ])('reads %s', (s, n) => { expect(T.parseDate(s)?.n).toBe(n); });
  it('rejects impossible dates', () => {
    expect(T.parseDate('2027-02-29')).toBeNull();
    expect(T.parseDate('Smarch 4, 2027')).toBeNull();
  });
  it('reads received times with a time zone', () => {
    expect(T.parseReceived('Oct 5, 2026 at 9:14 AM EDT')?.n).toBe(20261005);
    expect(T.parseReceived('2026-09-17 09:14')?.n).toBe(20260917);
  });
});

describe('parsing', () => {
  it('normalises platform names', () => {
    expect(['theknot', 'The Knot', 'knot', 'Wedding-Wire', 'contact form'].map(T.canonSource))
      .toEqual(['The Knot', 'The Knot', 'The Knot', 'WeddingWire', 'Website form']);
  });
  it('treats unlabelled paragraphs as plain messages that skip the form-field checks', () => {
    const rows = T.parse('Hello Photographer, kindly send your price.\n\nHi Dana, we loved your gallery at Hayes Hall.');
    expect(rows.map((r) => r.labelled)).toEqual([false, false]);
    const res = T.score(rows, 'Dana', 'photographer', []);
    expect(res[0].signals.map((s) => s.signal)).toEqual(['generic_greeting', 'template_phrasing', 'very_short']);
    expect(res[1].label).toBe('Looks real');
  });
  it('starts a new inquiry at a repeated Name line without separators', () => {
    const rows = T.parse('Name: A One\nMessage: first\nName: B Two\nMessage: second');
    expect(rows.map((r) => [r.name, r.message])).toEqual([['A One', 'first'], ['B Two', 'second']]);
  });
});

describe('money', () => {
  it('formats like score.py', () => {
    expect([T.money(1234.5), T.money(0.125), T.money(null), T.money0(579), T.money0(125.5)])
      .toEqual(['$1,234.50', '$0.13', 'n/a', '$579', '$125.50']);
  });
});
