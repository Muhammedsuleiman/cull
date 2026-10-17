import { MailLink, SettingText } from '@/components/Setting';
import { BUSINESS_ADDRESS, CONTACT_EMAIL } from '@/lib/config';
import styles from './SiteFooter.module.css';

export function SiteFooter() {
  return (
    <footer className={styles.sitefoot}>
      <div className="wrap">
        <p>Cull. <SettingText s={BUSINESS_ADDRESS} />. <MailLink s={CONTACT_EMAIL} /></p>
        <p>The Knot, WeddingWire, WeddingPro and Zola are trademarks of their owners. Cull is independent and is not affiliated with them. Quotes are from public reviews and are linked to their sources.</p>
      </div>
    </footer>
  );
}
