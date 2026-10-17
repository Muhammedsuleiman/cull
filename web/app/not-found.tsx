import type { Metadata } from 'next';
import { Logo } from '@/components/marks';

export const metadata: Metadata = {
  title: { absolute: 'Page not found · Cull' },
  robots: { index: false },
};

export default function NotFound() {
  return (
    <>
      <header className="bar">
        <div className="wrap topbar">
          <Logo href="/" srText=" home" />
          <a className="btn sm" href="/#audit">Run your own audit, free</a>
        </div>
      </header>
      <main className="wrap au">
        <div className="au-head"><span>Frame missing</span><span>404</span></div>
        <h1>That page isn&apos;t on this roll.</h1>
        <p className="au-meta">The link may be old or mistyped. The free audit and the sample report are both still here.</p>
        <p className="row" style={{ marginTop: '28px' }}>
          <a className="btn" href="/#audit">Check my inquiries</a>
          <a className="btn ghost" href="/sample-audit">See a sample report</a>
        </p>
      </main>
      <footer className="wrap foot">
        <span>Cull · independent lead audits for wedding pros</span>
        <span>Not affiliated with The Knot, WeddingWire or any lead platform</span>
      </footer>
    </>
  );
}
