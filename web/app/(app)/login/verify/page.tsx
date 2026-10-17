import type { Metadata } from 'next';
import { VerifyButton } from '../../_components/client';
import styles from '../../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Sign in · Cull' } };

type SP = Promise<{ [k: string]: string | string[] | undefined }>;

/* The emailed link lands here and the button signs in. Mail scanners that open every link (Outlook Safe Links
   and others) don't press buttons, so they can't use up the one-time token. */
export default async function VerifyPage({ searchParams }: { searchParams: SP }) {
  const sp = await searchParams;
  const token = typeof sp.token === 'string' ? sp.token : '';
  return (
    <div className={styles.signin}>
      <p className="kick">Members</p>
      <h1 className={styles.title}>One more click</h1>
      <p className={styles.sub}>Press the button to finish signing in on this device.</p>
      <VerifyButton token={token} />
    </div>
  );
}
