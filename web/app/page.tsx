import type { Metadata } from 'next';
import { AuditSection } from './_components/AuditSection';
import { Faq } from './_components/Faq';
import { Founding } from './_components/Founding';
import { Hero } from './_components/Hero';
import { Legal } from './_components/Legal';
import { Nav } from './_components/Nav';
import { Problem } from './_components/Problem';
import { Rules } from './_components/Rules';
import { SiteFooter } from './_components/SiteFooter';

export const metadata: Metadata = {
  title: { absolute: 'Cull · Lead audits for wedding vendors' },
  description: 'Paste your The Knot and WeddingWire inquiries and see in seconds which look real, which are unclear and which are likely fake, with the reasons and your cost per real lead. Free, and nothing leaves your browser.',
  alternates: { canonical: '/' },
  openGraph: {
    title: "How many of last month's wedding inquiries were real?",
    description: 'A free lead audit for wedding vendors. Paste your inquiries, get a contact sheet marked real, unclear and likely fake, with the reasons and your cost per real lead.',
    type: 'website',
    url: '/',
    images: [{ url: '/og.png', width: 1200, height: 630, alt: 'A contact sheet of wedding inquiries marked looks real, unclear and likely fake' }],
  },
  twitter: { card: 'summary_large_image' },
};

export default function Home() {
  return (
    <div className="landing">
      <a className="skip" href="#audit">Skip to the free audit</a>
      <Nav />
      <main id="top">
        <div className="wrap">
          <Hero />
        </div>
        <AuditSection />
        <Problem />
        <Rules />
        <Founding />
        <Faq />
        <Legal />
      </main>
      <SiteFooter />
    </div>
  );
}
