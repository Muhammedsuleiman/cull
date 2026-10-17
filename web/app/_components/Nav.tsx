import { Logo } from '@/components/marks';
import styles from './Nav.module.css';

export function Nav() {
  return (
    <header className={styles.nav}>
      <div className={'wrap ' + styles.inner}>
        <Logo href="#top" />
        <nav aria-label="Sections">
          <ul className={styles.links}>
            <li><a href="#audit">Free audit</a></li>
            <li><a href="#problem">The problem</a></li>
            <li><a href="#founding">Founding members</a></li>
            <li><a href="#faq">FAQ</a></li>
            <li><a href="/login">Sign in</a></li>
          </ul>
        </nav>
        <a className="btn sm" href="#audit">Check my inquiries</a>
      </div>
    </header>
  );
}
