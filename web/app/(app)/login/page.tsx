import type { Metadata } from 'next';
import { LoginForm } from '../_components/client';
import styles from '../app.module.css';

export const metadata: Metadata = { title: { absolute: 'Sign in · Cull' } };

type SP = Promise<{ [k: string]: string | string[] | undefined }>;

export default async function LoginPage({ searchParams }: { searchParams: SP }) {
  const sp = await searchParams;
  const join = sp.plan === 'founding';
  const next = join ? '/dashboard?join=1' : typeof sp.next === 'string' && sp.next.startsWith('/') ? sp.next : '/dashboard';
  return (
    <div className={styles.signin}>
      <p className="kick">{join ? 'Founding members · $39 a month' : 'Members'}</p>
      <h1 className={styles.title}>{join ? 'Become a founding member' : 'Sign in to Cull'}</h1>
      <p className={styles.sub}>
        {join
          ? 'First your email, so your account and forwarding address are ready. Then you pay $39 a month by card through Stripe. Month to month, with a full refund in your first 30 days.'
          : 'Enter the email you use for Cull and I’ll send you a link to sign in.'}
      </p>
      <LoginForm next={next} cta={join ? 'Email me a link to start' : 'Email me a sign-in link'} />
    </div>
  );
}
