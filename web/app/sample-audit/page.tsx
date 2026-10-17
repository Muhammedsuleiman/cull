import type { Metadata } from 'next';
import { Logo } from '@/components/marks';
import { Report, type ReportOptions } from '@/components/Report';
import { SAMPLE_CSV } from '@/lib/sample';
import { parse, score, type Spend } from '@/lib/scorer';

// The published sample report: the same run as `score.py sample_inquiries.csv ... --site-chrome`
// in demo/README.md, rendered at build time from the TypeScript scorer.
const results = score(parse(SAMPLE_CSV, true), 'Dana', 'photographer', ['OH']);
const spend: Spend = { 'The Knot': 450, 'WeddingWire': 129 };
const opts: ReportOptions = {
  variant: 'file',
  title: 'Sample lead audit',
  vendorLabel: 'Dana Reyes Photography (fictional)',
  category: 'photographer',
  states: ['OH'],
  period: '17 Sep to 16 Oct 2026 (30 days)',
  sample: true,
  drafts: 3,
  vendorName: 'Dana',
};

export const metadata: Metadata = {
  title: { absolute: 'Sample lead audit · Cull' },
  description: 'A lead audit: every inquiry marked looks real, unclear or likely fake, with the reasons, and the cost per real lead.',
  robots: { index: true },
};

export default function SampleAudit() {
  return (
    <>
      <header className="bar">
        <div className="wrap topbar">
          <Logo href="/" srText=" home" />
          <a className="btn sm" href="/#audit">Run your own audit, free</a>
        </div>
      </header>
      <main className="wrap au">
        <Report results={results} spend={spend} o={opts} />
      </main>
      <footer className="wrap foot">
        <span>Cull · independent lead audits for wedding pros</span>
        <span>Not affiliated with The Knot, WeddingWire or any lead platform</span>
      </footer>
    </>
  );
}
