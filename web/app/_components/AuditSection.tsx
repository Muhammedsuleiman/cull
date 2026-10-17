import { MailLink } from '@/components/Setting';
import { AUDIT_EMAIL } from '@/lib/config';
import { AuditTool } from './AuditTool';

export function AuditSection() {
  return (
    <section className="sec" id="audit" aria-labelledby="audit-h">
      <div className="wrap">
        <p className="kick">Free lead audit · runs in your browser</p>
        <h2 className="h2" id="audit-h">Paste last month&apos;s inquiries. Get your contact sheet.</h2>
        <p className="lede">Every inquiry is checked against the same published warning signs and marked with the reasons. Add what you pay each platform and you also get your cost per real lead.</p>
        <AuditTool
          hand={<>Would you rather I checked them by hand? Forward your last 30 inquiries to <MailLink s={AUDIT_EMAIL} subject="Free lead audit" />, tell me what you pay each platform, and I&apos;ll send a report back within 24 hours.</>}
        />
      </div>
    </section>
  );
}
