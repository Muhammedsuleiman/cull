/* The member app: sign-in, contact sheet, settings, forwarding set-up and the admin view. Shares the root
   layout, fonts and design tokens with the marketing pages; next.config.ts gives these routes a CSP that
   allows the same-origin API proxy. */
import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { Logo } from '@/components/marks';
import { apiGet, type Me } from '@/lib/api';
import { SignOutButton } from './_components/client';
import styles from './app.module.css';

export const metadata: Metadata = { robots: { index: false, follow: false } };

export default async function AppLayout({ children }: { children: ReactNode }) {
  const me = (await apiGet<Me>('/api/me')).data;
  return (
    <div className="app">
      <header className={styles.bar}>
        <div className={'wrap ' + styles.barIn}>
          <Logo href={me ? '/dashboard' : '/'} />
          {me && (
            <nav aria-label="Account">
              <ul className={styles.nav}>
                <li><a href="/dashboard">Contact sheet</a></li>
                <li><a href="/setup">Forwarding</a></li>
                <li><a href="/settings">Settings</a></li>
                {me.user.is_admin && <li><a href="/admin">Admin</a></li>}
                <li><SignOutButton /></li>
              </ul>
            </nav>
          )}
        </div>
      </header>
      <main className={'wrap ' + styles.main}>{children}</main>
      <footer className={'wrap ' + styles.foot}>
        Cull is independent and not connected to The Knot, WeddingWire or any lead platform. Nothing is ever sent to a couple: you send every reply yourself.
      </footer>
    </div>
  );
}
