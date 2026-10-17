# Cull website (Next.js)

The Cull marketing site with the free in-browser lead audit, rebuilt in React, and the member app (sign-in, contact sheet, settings, forwarding set-up, admin) that runs on the API in `../api/`. The static site in `../site/` is the reference it was matched against, and `../design/DESIGN.md` is the binding design spec.

Next.js 16 (App Router, TypeScript strict), plain CSS, npm. No Tailwind, no UI kit, no analytics.

## Run it

```sh
cd web
npm install
cp .env.example .env.local   # fill in what you have; blanks show a "not configured" marker
npm run dev                  # http://localhost:3000
```

Production build: `npm run build && npm start`.

## Pages

| Route | What it is |
|---|---|
| `/` | Landing page with the free audit (paste, CSV upload, drag and drop, 30-sample button), the problem, the published rules, founding members, FAQ, privacy and terms (`/#privacy`, `/#terms`). |
| `/sample-audit` | The sample report, rendered at build time from the TypeScript scorer. Same markup as `demo/score.py --site-chrome`. |
| `/sample`, `/privacy`, `/terms` | Redirects to `/sample-audit`, `/#privacy` and `/#terms`. Old static URLs (`/sample-audit.html`, `/index.html`) redirect too. |
| anything else | Not-found page. |

The member app lives in `app/(app)/` and talks to the API in `../api/`:

| Route | What it is |
|---|---|
| `/login`, `/login/verify` | Magic-link sign-in. `/login?plan=founding` is where every founding-member button goes. The emailed link opens `/login/verify`, whose button signs in (mail scanners don't press buttons, so they can't use up the token). |
| `/dashboard` | The contact sheet: every inquiry of the month as a marked frame in arrival order, the reasons, the reply drafts with a copy button, the month's cost per real lead from the spend entered there, and the founding-member card with Stripe Checkout for accounts that haven't paid. |
| `/settings` | Business details, tone, packages, past replies, sign-off, where results go, and the Stripe billing portal. |
| `/setup` | The forwarding address and the Gmail and Outlook steps, with Gmail's confirmation code once it arrives. |
| `/admin` | Accounts, the review queue (failed drafts or emails, unreadable mail) with retry, recent activity, model-call and email health. Only for `CULL_ADMIN_EMAILS`. |
| `/api/*` | Same-origin proxy to `API_ORIGIN/cull/api/*` (`app/api/[...path]/route.ts`). |

Server components read the API with the visitor's session cookie (`lib/api.ts`); the interactive parts are in `app/(app)/_components/client.tsx`. These routes get their own Content-Security-Policy in `next.config.ts` with `connect-src 'self'` and `form-action 'self'` for the proxy; the marketing pages keep `connect-src 'none'`.

## Layout

| Path | What it holds |
|---|---|
| `lib/scorer.ts` | The scorer: parser, rubric, costs. A line-for-line port of `demo/score.py`. No imports and only erasable TypeScript, so `node` can load it directly. |
| `lib/report.ts` | Report helpers (short names, dates, frame numbers, card order, reply drafts, spend and state parsing). |
| `lib/sample.ts` | The 30 sample inquiries, byte for byte `demo/sample_inquiries.csv`. Regenerate with `npm run sync:sample`. |
| `lib/config.ts` | Every setting that was a `{{PLACEHOLDER}}`, read from the environment in one place. |
| `components/Report.tsx` | The report (headline numbers, contact sheet, platform table, reason cards, drafts, rubric), shared by the audit and the sample page. |
| `components/marks.tsx` | The circle, question mark, cross, strike and logo ring, with the exact paths from DESIGN.md. |
| `app/_components/` | The landing page sections, each with its CSS Module. `AuditTool.tsx` is the only client component. |
| `app/globals.css` | Design tokens (light, and dark via `prefers-color-scheme`), base type and the report styles. The block between the `REPORT-CSS` markers must equal `REPORT_CSS` in `score.py`. |
| `emails/` | The two email templates, copied as they are. `score.py --email-out` still fills `../email/audit-ready.html`. |
| `public/og.png` | The link-preview image (1200 × 630). |

The report keeps the plain class names from `score.py` (`.fr`, `.nt`, `.big` and so on) so the same stylesheet serves the website and the HTML reports `score.py` writes for hand audits. Everything else uses CSS Modules.

## Settings

All optional at build time. Pages are prerendered, so a change needs a new build.

| Variable | Used for |
|---|---|
| `API_ORIGIN` | Server only: where the Cull API runs, for the member app and its `/api` proxy. Locally `http://localhost:8000`. |
| `AUDIT_EMAIL` | The "check them by hand" line under the audit. |
| `CONTACT_EMAIL` | FAQ, privacy, terms and footer. Never Subomi's monitored work address. |
| `BUSINESS_ADDRESS` | Footer, on one line. |
| `SITE_URL` | Canonical links and `og:image`. Defaults to `https://usecull.com`. |

A missing value shows a dashed "NAME not configured" marker where it would appear, and a link that needs it becomes plain text (a button turns grey and inert), so there is never a broken link. `npm run build` prints the list of missing settings.

## Privacy guarantees

- The audit runs entirely in the browser. `AuditTool.tsx` reads pasted text or a file with `FileReader` and never calls `fetch`.
- `next.config.ts` sends the static site's security headers. The Content-Security-Policy keeps `connect-src 'none'`, `form-action 'none'`, `default-src 'none'`, `base-uri 'none'` and `frame-ancestors 'none'`. Compared with `../site/vercel.json` it adds `'self'` for Next's own script and style files, and fonts now come from this site (`next/font` self-hosts them), so Google Fonts is no longer allowed or contacted.
- Pages link to each other with plain `<a>` tags. `next/link` would prefetch page data with `fetch`, which the policy forbids. The lint rule that prefers `<Link>` is switched off for that reason.

## Checks

```sh
npm run lint        # ESLint (eslint-config-next)
npm test            # Vitest: the scorer against score.py and the static page on every fixture,
                    # and the sample page's markup against score.py's
npm run parity      # node ../demo/parity.mjs: Python, the static page and lib/scorer.ts agree
npm run build       # type-checks and prerenders
```

The page checks compare the React pages with the static ones. Build with the placeholders set to their literal text so the copy matches, start the server, run the script, then stop the server:

```sh
AUDIT_EMAIL='{{AUDIT_EMAIL}}' \
CONTACT_EMAIL='{{CONTACT_EMAIL}}' BUSINESS_ADDRESS='{{BUSINESS_ADDRESS}}' \
  npm run build
npx next start -p 3123 &
BASE=http://localhost:3123 npm run check:pages
kill %1
```

It screenshots `/`, `/` after the sample audit and `/sample-audit` at 390 and 1440 px in light and dark next to the static pages, writes pixel diffs to `.checks/`, runs axe-core, checks for horizontal overflow and console errors, drives the audit every way in (sample, paste of each messy fixture, CSV upload, drag and drop, spend boxes, "check another batch") and requires the same result and status text as the static page with zero network requests. Rebuild without the placeholder values afterwards.

The landing page's founding copy changed on 17 Oct 2026 (no launch-date refund, joining through `/login?plan=founding`), so those sections now differ from the static reference on purpose.

The member app has its own end-to-end check, `scripts/check-app.mjs`: a real browser signs up by magic link, a signed Stripe webhook unlocks the account, the 30 sample inquiries arrive as simulated emails, and every app page is checked at 390 and 1440 px in light and dark with axe-core, overflow and console checks. Start the API and the built site first (`../api/README.md`, "Run the whole flow locally"), then `BASE=http://localhost:3123 API=http://127.0.0.1:8123 node scripts/check-app.mjs`.

When you change the scorer, change `../demo/score.py` and `lib/scorer.ts` together and run `npm test` and `npm run parity`. The static page's copy in `../site/index.html` is kept for reference and is still checked by the parity script.

## Deploy to Vercel

Nothing has been deployed. When the items in `../DEPLOY.md` exist:

1. Push the kit to its GitHub repo and import it in Vercel (Add New, Project).
2. Root Directory: `web`. Framework Preset: Next.js (detected). Leave build and output settings at their defaults.
3. Project, Settings, Environment Variables: add the settings above for Production and Preview.
4. Deploy, then add `usecull.com` and `www.usecull.com` under Settings, Domains (redirect `www` to the apex).

From the terminal instead: `cd web && npx vercel` (link the project, root is the current folder), then `npx vercel --prod`.
