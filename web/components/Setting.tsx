/* Rendering for values from lib/config.ts. A missing value never becomes a broken link: links turn into
   plain text, and the gap is marked "not configured" so it is obvious in development and in a preview. */
import type { ReactNode } from 'react';
import type { Setting } from '@/lib/config';

function Unset({ s }: { s: Setting }) {
  return (
    <span className="unset" title={'Set ' + s.env + ' (see .env.example)'}>
      {s.env} not configured
    </span>
  );
}

/** A plain text value, such as the launch date or the postal address. */
export function SettingText({ s }: { s: Setting }) {
  return s.value !== null ? <>{s.value}</> : <Unset s={s} />;
}

/** An email address shown as a mailto link. */
export function MailLink({ s, subject }: { s: Setting; subject?: string }) {
  if (s.value === null) return <Unset s={s} />;
  const href = 'mailto:' + s.value + (subject ? '?subject=' + encodeURIComponent(subject) : '');
  return <a href={href}>{s.value}</a>;
}

/** A button-styled link to an external URL, such as the Stripe payment link. */
export function SettingButton({ s, className, children }: { s: Setting; className: string; children: ReactNode }) {
  if (s.value !== null) return <a className={className} href={s.value}>{children}</a>;
  return (
    <span className="unset-btn">
      <span className={className + ' is-unset'} aria-disabled="true">{children}</span>
      <Unset s={s} />
    </span>
  );
}
