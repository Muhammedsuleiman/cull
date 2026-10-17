# Deploying Cull

Nothing here has been deployed, bought or signed up for. Every step below is for Subomi to run once the items in section 1 exist.

## What gets deployed

`web/` is a Next.js app (see `web/README.md`). It replaced the static `site/` folder, which is kept for reference only (`site/SUPERSEDED.md`).

| Path | What it is |
|---|---|
| `web/app/page.tsx` | Landing page with the free in-browser audit. |
| `web/app/sample-audit/page.tsx` | The sample report, prerendered from `web/lib/scorer.ts` with the same markup `demo/score.py --site-chrome` writes. |
| `web/public/og.png` | Link-preview image, rendered from the hero by `design/render_og.mjs`. |
| `web/next.config.ts` | Redirects (`/sample` to `/sample-audit`) and security headers. The Content-Security-Policy blocks every network request from the page (`connect-src 'none'`), which is what makes "nothing is uploaded" enforceable. Keep it. |
| `web/.env.example` | Every setting below, with comments. |

## 1. What Subomi must provide

| # | Item | Used for | Notes |
|---|---|---|---|
| 1 | **Buy `usecull.com`** | The website, and later `in.usecull.com` for members' forwarding addresses | Unregistered at 2026-10-16 23:34 UTC. Run the trademark check in `names.md` first. |
| 2 | **Buy `trycull.com`** | Cold email only (two inboxes under Subomi's name, SPF, DKIM, DMARC, a few days of warm-up) | Keeps any deliverability damage away from `usecull.com`. |
| 3 | **A Vercel account** (Hobby is fine) | Hosting `web/` | |
| 4 | **Stripe Payment Link**, $39 a month, recurring | `{{STRIPE_PAYMENT_LINK}}` | Product name "Cull founding member", collect email, no trial. After 20 members, deactivate the link. Set the confirmation message to "Thanks. I'll email your forwarding address within a few hours." |
| 5 | **Contact address**, for example `hello@usecull.com` | `{{CONTACT_EMAIL}}` | A real inbox Subomi reads. Never Subomi's monitored work address or anything on that domain. |
| 6 | **Audit address**, for example `audit@usecull.com` (can be the same inbox) | `{{AUDIT_EMAIL}}` | Receives hand-audit requests and members' forwarded inquiries. |
| 7 | **Postal address** | `{{BUSINESS_ADDRESS}}` | Required by CAN-SPAM in every cold email. A US PO box or virtual mailbox is fine. |
| 8 | **Launch date** for the automatic version, for example "November 14, 2026" | `{{LAUNCH_DATE}}` | Missing it triggers automatic full refunds, so pick it carefully (the brief suggests test end plus 3 weeks). |
| 9 | Approval of the copy in `web/app/`, `email/` and `outreach.md` | | |

## 2. Every setting still to fill

The website reads these from environment variables (set them in Vercel, or in `web/.env.local` for local runs). Until a value is set, the page shows a dashed "NAME not configured" marker in its place and any link that needs it stays plain text.

| Variable or placeholder | Where | Fill with |
|---|---|---|
| `NEXT_PUBLIC_STRIPE_PAYMENT_LINK` | Website: founding card and the offer under every audit result | The Stripe link from item 4 (`https://buy.stripe.com/...`) |
| `AUDIT_EMAIL` | Website: the hand-audit line. `{{AUDIT_EMAIL}}` in `outreach.md` | Item 6 |
| `CONTACT_EMAIL` | Website: FAQ, privacy, terms, footer. `{{CONTACT_EMAIL}}` in `email/*.html` | Item 5 |
| `BUSINESS_ADDRESS` | Website footer. `{{BUSINESS_ADDRESS}}` in `email/*.html` and `outreach.md` | Item 7, on one line |
| `LAUNCH_DATE` | Website: founding terms, FAQ, terms. `{{LAUNCH_DATE}}` in `email/welcome.html` | Item 8 |
| `SITE_URL` | Website: canonical link and `og:image` (defaults to `https://usecull.com`). `{{SITE_URL}}` in `outreach.md` | `https://usecull.com` |
| `{{first_name}}`, `{{forwarding_address}}` | `email/welcome.html` | Per member, when sending |
| `{{your_notes}}`, `{{report_link}}` and the counts | `email/audit-ready.html` | Filled by `score.py --email-out`, except `{{your_notes}}` which you write |

The email templates still use `{{...}}` placeholders (they are copied unchanged into `web/emails/` for the future app). Fill them in one go from the kit folder (macOS `sed`; edit the values first):

```sh
CONTACT='hello@usecull.com'
ADDRESS='Cull, PO Box 0000, City, ST 00000'
LAUNCH='November 14, 2026'
sed -i '' -e "s#{{CONTACT_EMAIL}}#$CONTACT#g" -e "s#{{BUSINESS_ADDRESS}}#$ADDRESS#g" -e "s#{{LAUNCH_DATE}}#$LAUNCH#g" \
  email/welcome.html email/audit-ready.html
```

Before deploying, `cd web && npm run build` prints any website setting that is still missing.

## 3. Deploy to Vercel

**From the dashboard**

1. Push the kit to its private GitHub repo.
2. Vercel, Add New, Project, import the repo.
3. Root Directory: `web`. Framework Preset: Next.js (detected). Build and output settings: leave at the defaults.
4. Settings, Environment Variables: add the variables from section 2 for Production and Preview.
5. Deploy.

**From the terminal**

```sh
cd web
npx vercel            # first run: log in, create the project, accept the detected Next.js settings
npx vercel env add NEXT_PUBLIC_STRIPE_PAYMENT_LINK   # and the other settings from section 2
npx vercel --prod     # when the preview looks right
```

**Domain:** Project, Settings, Domains, add `usecull.com` and `www.usecull.com` (redirect `www` to the apex). Add the DNS records Vercel shows at the registrar. HTTPS is automatic.

## 4. Check it after deploying

1. Open `https://usecull.com` on a phone, in light and dark mode.
2. Press "Try it with 30 sample inquiries". Expect 13 look real, 4 unclear, 13 likely fake, $19.30 struck through and $44.54 ringed.
3. With the browser's network panel open, run an audit: there should be no request at all after the page loads.
4. `curl -sI https://usecull.com | grep -i content-security-policy` shows the policy from `web/next.config.ts`.
5. Click both founding-member buttons: they open the Stripe link.
6. `https://usecull.com/sample` lands on the sample report.
7. Paste the link into a Slack or iMessage draft to check the `og.png` preview.

## 5. Keeping it honest after launch

- Change the scorer only together: `demo/score.py` and `web/lib/scorer.ts` (and the reference copy in `site/index.html` while it is kept), then `node demo/parity.mjs` and `cd web && npm test`.
- After any change to the report styles or the sample data, regenerate the sample reports (command in `demo/README.md`), copy the `REPORT-CSS` block into `web/app/globals.css`, run `cd web && npm run sync:sample`, and rerun the parity check.
- Adding analytics of any kind needs the privacy section and the CSP in `web/next.config.ts` to change first. The page currently promises no cookies, no pixels and no third-party analytics.
- Real vendor inquiries never go in git. `.gitignore` excludes `audits/`, `inbox/`, `*.private.*`, `suppression.csv` and `tracker.csv`; keep them there and delete them on the published schedule.
