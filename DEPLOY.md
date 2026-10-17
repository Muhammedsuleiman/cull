# Deploying Cull

Nothing here has been deployed, bought or signed up for. Every step below is for Subomi to run once the items in section 1 exist.

## What gets deployed

Two parts:

- `web/` is the Next.js site and member app (see `web/README.md`), deployed to Vercel. It replaced the static `site/` folder, which is kept for reference only (`site/SUPERSEDED.md`).
- `api/` is the backend (see `api/README.md`). It is a mountable package: in production it runs inside the shared products host (one Render web service in Frankfurt, one Postgres database, one cron job), with every route under `/cull`. The site reaches it through its own `/api` proxy, so set `API_ORIGIN` on Vercel to the host's URL.

| Path | What it is |
|---|---|
| `web/app/page.tsx` | Landing page with the free in-browser audit. |
| `web/app/(app)/` | The member app: `/login`, `/dashboard` (contact sheet), `/settings`, `/setup` (forwarding), `/admin`. |
| `web/app/api/[...path]/route.ts` | Same-origin proxy to the API (`/api/x` on the site is `API_ORIGIN/cull/api/x`). |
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
| 4 | **Stripe** (done 17 Oct 2026) | Founding plan | Product `prod_VSGMxiMJXHREbE`, price `price_1URLpmItIqiu5PpOYwDGfd6u` ($39/month), Payment Link https://buy.stripe.com/8x2fZidR5d0J79m6Mc0gw03. Still to do: the webhook endpoint `https://<host>/cull/stripe/webhook` with events `checkout.session.completed`, `customer.subscription.created/updated/deleted`, `invoice.payment_failed`, its signing secret into `CULL_STRIPE_WEBHOOK_SECRET`, and the customer portal switched on (cancel at period end). Deactivate the Payment Link once 20 founding members are paying. |
| 5 | **Contact address**, for example `hello@usecull.com` | `{{CONTACT_EMAIL}}` | A real inbox Subomi reads. Never Subomi's monitored work address or anything on that domain. |
| 6 | **Audit address**, for example `audit@usecull.com` (can be the same inbox) | `{{AUDIT_EMAIL}}` | Receives hand-audit requests and members' forwarded inquiries. |
| 7 | **Postal address** | `{{BUSINESS_ADDRESS}}` | Required by CAN-SPAM in every cold email. A US PO box or virtual mailbox is fine. |
| 8 | **Postmark account** | Receiving forwarded inquiries and sending results | A server with an inbound stream and an outbound (transactional) stream. Inbound webhook URL: `https://<host>/cull/inbound/postmark?token=<CULL_INBOUND_TOKEN>`. Verify the sending domain (`usecull.com`: DKIM and Return-Path records). Server token into `POSTMARK_SERVER_TOKEN`. |
| 9 | **Inbound domain DNS** | Members' forwarding addresses | `MX in.usecull.com -> inbound.postmarkapp.com` (priority 10), then set `in.usecull.com` as the inbound domain on the Postmark server. |
| 10 | **Anthropic API key** | Reply drafts (`claude-sonnet-5-5`) | `ANTHROPIC_API_KEY`, shared by every product on the host. |
| 11 | **Hosting** | The API | The shared host (Render, Frankfurt, one Postgres). Mount `cull.router`, call `cull.router.startup()/shutdown()` in its lifespan, run `cull.jobs.run_retention()` from its cron, run `alembic upgrade head` in `api/` on deploy. Details in `api/README.md`. |
| 9 | Approval of the copy in `web/app/`, `email/` and `outreach.md` | | |

## 2. Every setting still to fill

The website reads these from environment variables (set them in Vercel, or in `web/.env.local` for local runs). Until a value is set, the page shows a dashed "NAME not configured" marker in its place and any link that needs it stays plain text.

| Variable or placeholder | Where | Fill with |
|---|---|---|
| `API_ORIGIN` | Website, server only: where the API runs, for the member app and its `/api` proxy | The shared host's URL, e.g. `https://products-host.onrender.com` (no trailing slash, no `/cull`) |
| `AUDIT_EMAIL` | Website: the hand-audit line. `{{AUDIT_EMAIL}}` in `outreach.md` | Item 6 |
| `CONTACT_EMAIL` | Website: FAQ, privacy, terms, footer. `{{CONTACT_EMAIL}}` in `email/*.html` | Item 5 |
| `BUSINESS_ADDRESS` | Website footer. `{{BUSINESS_ADDRESS}}` in `email/*.html` and `outreach.md` | Item 7, on one line |
| `SITE_URL` | Website: canonical link and `og:image` (defaults to `https://usecull.com`). `{{SITE_URL}}` in `outreach.md` | `https://usecull.com` |
| `web/emails/*.html` placeholders | Every email the API sends (welcome, sign-in, inquiry results, notices, monthly report) | Filled by the API at send time, including `CONTACT_EMAIL` and `BUSINESS_ADDRESS` from `CULL_CONTACT_EMAIL` and `CULL_BUSINESS_ADDRESS`. Never edit them with `sed`. |
| `{{your_notes}}`, `{{report_link}}` and the counts | `email/audit-ready.html` | Filled by `score.py --email-out`, except `{{your_notes}}` which you write |

The hand-sent copies in `email/` (the audit-ready email that `score.py --email-out` fills) still need the two addresses. Fill them in the `email/` folder only, never in `web/emails/` (macOS `sed`; edit the values first):

```sh
CONTACT='hello@usecull.com'
ADDRESS='Cull, PO Box 0000, City, ST 00000'
sed -i '' -e "s#{{CONTACT_EMAIL}}#$CONTACT#g" -e "s#{{BUSINESS_ADDRESS}}#$ADDRESS#g" \
  email/audit-ready.html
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
npx vercel env add API_ORIGIN   # and the other settings from section 2
npx vercel --prod     # when the preview looks right
```

**Domain:** Project, Settings, Domains, add `usecull.com` and `www.usecull.com` (redirect `www` to the apex). Add the DNS records Vercel shows at the registrar. HTTPS is automatic.

## 4. Check it after deploying

1. Open `https://usecull.com` on a phone, in light and dark mode.
2. Press "Try it with 30 sample inquiries". Expect 13 look real, 4 unclear, 13 likely fake, $19.30 struck through and $44.54 ringed.
3. With the browser's network panel open, run an audit: there should be no request at all after the page loads.
4. `curl -sI https://usecull.com | grep -i content-security-policy` shows the policy from `web/next.config.ts`.
5. Click both founding-member buttons: they open `/login?plan=founding`. Sign in with a real address, press "Pay $39 a month with Stripe", and check Stripe Checkout opens on the Cull price. (Use a test-mode key and price on a preview deployment to go through payment without charging.)
8. Forward one inquiry to your own forwarding address and check the result email arrives within a few minutes and the frame appears on the contact sheet.
6. `https://usecull.com/sample` lands on the sample report.
7. Paste the link into a Slack or iMessage draft to check the `og.png` preview.

## 5. Keeping it honest after launch

- Change the scorer only together: `demo/score.py` and `web/lib/scorer.ts` (and the reference copy in `site/index.html` while it is kept), then `node demo/parity.mjs` and `cd web && npm test`.
- After any change to the report styles or the sample data, regenerate the sample reports (command in `demo/README.md`), copy the `REPORT-CSS` block into `web/app/globals.css`, run `cd web && npm run sync:sample`, and rerun the parity check.
- Adding analytics of any kind needs the privacy section and the CSP in `web/next.config.ts` to change first. The page currently promises no cookies, no pixels and no third-party analytics.
- Real vendor inquiries never go in git. `.gitignore` excludes `audits/`, `inbox/`, `*.private.*`, `suppression.csv` and `tracker.csv`; keep them there and delete them on the published schedule.
