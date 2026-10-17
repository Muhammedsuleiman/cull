# Cull API

The backend for Cull. A wedding vendor forwards their The Knot and WeddingWire inquiry emails to their own Cull address. Each one is parsed, scored with the published rubric, and for the ones that look real or unclear a first reply is drafted in the vendor's voice with Claude. Within minutes the vendor gets an email with the verdict, the reasons and the draft. Likely fakes get a one-line note. **Nothing is ever sent to a couple.** Every inquiry also lands on the vendor's contact-sheet dashboard (`../web/app/(app)/`) with the month's cost per real lead.

Python 3.12, FastAPI, SQLAlchemy 2, Alembic, uv. SQLite locally, Postgres in production. Nothing here has been deployed, and no account has been created anywhere.

```
Postmark inbound webhook ──> raw email stored ──> routed to the account by its forwarding address
   ──> parsed (The Knot, WeddingWire, or the generic parser) ──> scored with demo/score.py
   ──> real and unclear: reply drafted with Claude ──> verdict email to the vendor (Postmark)
   ──> contact sheet on the website
Stripe webhooks ──> the account's entitlement          Worker: retries, late drafts, monthly report
Cron ──> cull.jobs.run_retention() deletes what the privacy promises say must go
```

## How Cull is hosted

Cull runs inside a **shared products host**: one Render web service (Frankfurt), one Postgres database and one cron job serving every product's backend (Cull, Stip, and later Board, Wend, Tab). So this package is mountable:

- **Routes:** `cull.router.router` is a FastAPI `APIRouter`; every route is under `/cull`.
- **Database:** every table is in the Postgres schema `cull`, and Alembic keeps its own version table there (`cull.alembic_version`). On SQLite the schema is translated away.
- **Settings:** Cull's own are prefixed `CULL_`. Four are shared by the whole host and stay unprefixed: `DATABASE_URL`, `ANTHROPIC_API_KEY`, `POSTMARK_SERVER_TOKEN`, `SESSION_SECRET`.
- **Jobs:** `cull.jobs.run_retention()`, `run_sweep()` and `run_monthly()` are plain functions for the host's cron.

`cull/app.py` is a thin standalone app that mounts the same router, for local development and the tests.

### Mounting it in the host

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
import cull.router

@asynccontextmanager
async def lifespan(app):
    await cull.router.startup()   # checks production settings, starts Cull's worker thread
    yield
    cull.router.shutdown()

app = FastAPI(lifespan=lifespan)
app.include_router(cull.router.router)   # everything under /cull
```

The host's cron job (hourly is right):

```python
from cull.jobs import run_retention
run_retention()            # returns the counts it deleted; also logged and stored in cull.retention_runs
```

On every deploy, before starting the web process, run Cull's migrations from this folder with the host's `DATABASE_URL`:

```sh
cd api && alembic upgrade head      # creates schema "cull" if needed; version table cull.alembic_version
```

The package needs two files from the kit at runtime: the scorer `../demo/score.py` (the one shared implementation of the rubric) and the email templates in `../web/emails/`. Keep the kit's layout when moving the code into the host repo, or point `CULL_SCORER_PATH` and `CULL_EMAIL_TEMPLATES_DIR` at their new places. The host's Python environment needs the dependencies in `pyproject.toml` (`uv export --no-dev > requirements.txt` if the host uses pip).

One caution: if the Postgres role the host connects as is itself named `cull`, Postgres treats the `cull` schema as that role's default and Alembic's change detection gets confused. Use a host-wide role name.

### URLs to register

With the host at `https://HOST`:

| Where | URL | Notes |
|---|---|---|
| Postmark, inbound webhook | `https://HOST/cull/inbound/postmark?token=<CULL_INBOUND_TOKEN>` | Or basic auth in the URL instead: `https://<user>:<pass>@HOST/cull/inbound/postmark` with `CULL_INBOUND_BASIC_USER` and `CULL_INBOUND_BASIC_PASS`. Tick "Include raw email content" off; the JSON parts are enough. |
| Stripe, webhook endpoint | `https://HOST/cull/stripe/webhook` | Events: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.payment_failed`. Its signing secret goes in `CULL_STRIPE_WEBHOOK_SECRET`. |
| Website (Vercel) | `API_ORIGIN=https://HOST` | The site proxies `/api/*` to `HOST/cull/api/*`. |
| Health check | `https://HOST/cull/healthz` | 200 when the database answers, 503 otherwise. |

## What Subomi needs to provide

1. **Postmark account.** One server with an inbound stream and the default transactional stream. Verify `usecull.com` as a sending domain (DKIM and Return-Path DNS records Postmark shows). Put the server token in `POSTMARK_SERVER_TOKEN`.
2. **Inbound domain DNS.** `in.usecull.com MX 10 inbound.postmarkapp.com`, then set `in.usecull.com` as the server's inbound domain and the webhook URL above. Every member's address (`dana-7k2q@in.usecull.com`) then arrives at the one webhook.
3. **Anthropic API key** in `ANTHROPIC_API_KEY`.
4. **Stripe.** The product and price exist (`price_1URLpmItIqiu5PpOYwDGfd6u`, $39/month, The Meridian Intelligence account, live mode). Still needed: the secret key (`STRIPE_SECRET_KEY` for the host or `CULL_STRIPE_SECRET_KEY`), the webhook endpoint above and its signing secret, and the customer portal switched on in the Dashboard (allow cancelling at period end and updating the card).
5. **Hosting:** the shared host, with `SESSION_SECRET` (a long random string) and the settings below.
6. `CULL_BUSINESS_ADDRESS` (the CAN-SPAM postal address in every email footer) and `CULL_ADMIN_EMAILS` (Subomi's address for the admin view).

## Run it locally

```sh
cd api
uv sync                                   # Python 3.12 and every dependency, from uv.lock
cp .env.example .env                      # works as is: SQLite, emails to ./outbox, offline draft stub
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn cull.app:app --reload --port 8000
```

### Run the whole flow locally

With the API running (above, plus `CULL_ADMIN_EMAILS=you@example.com` and `CULL_STRIPE_WEBHOOK_SECRET=whsec_dev` in `.env`):

```sh
cd ../web && API_ORIGIN=http://localhost:8000 npm run dev      # http://localhost:3000
```

1. Open `http://localhost:3000/login?plan=founding`, enter an email. The sign-in email is an `.eml` file in `api/outbox/`; open it and follow the link (with `CULL_APP_URL=http://localhost:3000`).
2. Pay, offline: `uv run python scripts/simulate_stripe.py --email you@example.com` sends signed Stripe fixture events. The account becomes a founding member and the welcome email lands in `outbox/`.
3. Forward inquiries, offline: `uv run python scripts/simulate_inbound.py --to <your forwarding address> --sample` posts the 30 sample inquiries as The Knot and WeddingWire notification emails (`--fixture NAME` for single cases, `--list` for the names). Each verdict email lands in `outbox/`, and the contact sheet fills up (the sample spans September and October 2026).
4. `uv run python -m cull.jobs retention` runs the deletions by hand.

`../web/scripts/check-app.mjs` drives all of this in a real browser and checks every app page (see `../web/README.md`).

Without `ANTHROPIC_API_KEY` the drafts come from an offline stub (`CULL_AI_PROVIDER=stub`); with a key they come from Claude. With `CULL_EMAIL_PROVIDER=file` nothing is ever sent: each email is an `.eml` file you can open in any mail app.

## Tests

```sh
uv run pytest                                                         # SQLite
CULL_TEST_POSTGRES_URL=postgresql://user@localhost/scratch uv run pytest   # the same suite on Postgres (drops schema "cull" there)
```

64 tests, none of which call a paid API or send email (the model client is a stub, Stripe is a fake gateway plus signed fixture payloads, email goes to files). They cover:

- **Rubric parity:** the API scores with `demo/score.py` itself, and on every demo fixture its results equal `web/lib/scorer.ts`'s (run through Node), the same cases as `demo/parity.mjs`.
- **The whole flow:** magic-link sign-up, Checkout Session parameters, Stripe webhooks unlocking the account, an inquiry held before payment and released after, the 30 sample inquiries in as notification emails, and the contact sheet matching the published sample audit label for label (13 look real, 4 unclear, 13 likely fake, $44.54 per real lead), one email per inquiry to the vendor only, drafts for real and unclear only, every model call logged with its prompt version, and no customer text in the logs.
- **Parsers:** every inbound fixture, including HTML-table and text notifications, hand-forwarded ones, a batch of forwards, a website form, a direct email and Gmail's forwarding confirmation (relayed to the vendor).
- **Inbound security:** token and basic auth, size limit, per-IP and per-account rate limits, provider retries, unrouted mail, mail loops.
- **Stripe:** signatures, Payment Link checkouts creating or linking an account by email, subscription events that arrive before the checkout, other products on the same Stripe account ignored, out-of-order events, cancellation, failed payments, the founding cap, the billing portal.
- **Failures:** a model outage marks the draft failed, raises it in the admin queue, tells the vendor it's late, retries with backoff and emails the draft when it arrives; an email outage is retried.
- **Retention**, the admin view, the monthly report, templates, the real Anthropic client's request shape (against a fake SDK), and the migrations on SQLite and Postgres.

## Settings

Cull's own settings are prefixed `CULL_`; the four shared ones are not. Everything is in `.env.example` with comments.

| Variable | Default | What it is |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./cull-dev.db` | Shared. Postgres in production (`postgres://` and `postgresql://` both work); tables live in schema `cull`. |
| `SESSION_SECRET` | dev value | Shared, required in production. Signs the session cookie and keys the duplicate fingerprints. |
| `ANTHROPIC_API_KEY` | | Shared. Reply drafts. |
| `POSTMARK_SERVER_TOKEN` | | Shared. Sending email. |
| `CULL_ENV` | `development` | `production` refuses to start until every required setting is present. |
| `CULL_APP_URL` | `http://localhost:3000` | The website's origin, for links in emails and Stripe return URLs. |
| `CULL_ADMIN_EMAILS` | | Comma-separated emails that get the admin view. |
| `CULL_INBOUND_DOMAIN` | `in.usecull.com` | The domain of the forwarding addresses. |
| `CULL_INBOUND_TOKEN` | | Token the inbound webhook URL must carry (`?token=`). |
| `CULL_INBOUND_BASIC_USER`, `CULL_INBOUND_BASIC_PASS` | | Or basic-auth credentials in the webhook URL. |
| `CULL_INBOUND_MAX_BYTES` | 5242880 | Largest inbound payload accepted (413 above). |
| `CULL_INBOUND_RATE_PER_MINUTE` | 120 | Inbound webhook calls per IP per minute (429 above; Postmark retries). |
| `CULL_INBOUND_RATE_PER_ACCOUNT_HOUR` | 200 | Inbound emails per forwarding address per hour. |
| `CULL_EMAIL_PROVIDER` | `file` | `postmark` in production. `file` writes `.eml` files and never sends. |
| `CULL_POSTMARK_MESSAGE_STREAM` | `outbound` | Postmark's transactional stream. |
| `CULL_EMAIL_FROM` | `Subomi at Cull <hello@usecull.com>` | Sender of every email (domain verified in Postmark). |
| `CULL_CONTACT_EMAIL` | `hello@usecull.com` | Reply-to and footer address. |
| `CULL_BUSINESS_ADDRESS` | | Required in production. Postal address in every footer. |
| `CULL_OUTBOX_DIR` | `./outbox` | Where `file` emails go. |
| `CULL_AI_PROVIDER` | `anthropic` if a key is set, else `stub` | `anthropic` is required in production. |
| `CULL_ANTHROPIC_MODEL` | `claude-sonnet-5-5` | Drafting model. |
| `CULL_ANTHROPIC_EFFORT` | `low` | Effort for drafts (short replies). |
| `CULL_ANTHROPIC_TIMEOUT` | 45 | Seconds per attempt. |
| `CULL_ANTHROPIC_MAX_RETRIES` | 2 | SDK retries (connection errors, 408, 409, 429, 5xx) before the draft is marked failed. |
| `CULL_ANTHROPIC_FALLBACKS` | 1 | Server-side refusal fallback (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`). |
| `CULL_DRAFT_MAX_ATTEMPTS` | 4 | Draft attempts before it stays failed in the admin queue (backoff 2, 10, 30 minutes). |
| `CULL_STRIPE_SECRET_KEY` (or `STRIPE_SECRET_KEY`) | | Creating Checkout and portal sessions; looking up a subscription when a Payment Link checkout carries no metadata. |
| `CULL_STRIPE_WEBHOOK_SECRET` | | Required. Verifies Stripe webhooks. |
| `CULL_STRIPE_PRICE_ID` | `price_1URLpmItIqiu5PpOYwDGfd6u` | The $39/month founding price (not a secret). |
| `CULL_STRIPE_PRODUCT_TAG` | `cull` | Events whose metadata has `product=cull` are Cull's. |
| `CULL_FOUNDING_CAP` | 20 | Founding Checkout is refused once this many founding members are paying. |
| `CULL_RETAIN_INQUIRY_DAYS` | 90 | Inquiries and raw emails deleted this long after arriving. |
| `CULL_RETAIN_FINGERPRINT_DAYS` | 180 | Duplicate fingerprints deleted after this. |
| `CULL_RETAIN_UNROUTED_DAYS` | 7 | Unrouted mail, Gmail confirmations and relayed codes deleted after this. |
| `CULL_PURGE_AFTER_CANCEL_DAYS` | 6 | Days after a membership ends before its inquiries are deleted (the site promises within 7). |
| `CULL_RUN_WORKER` | 1 | In-process worker thread (retries every 30 s, retention hourly, monthly reports). |
| `CULL_WORKER_INTERVAL_SECONDS` | 30 | |
| `CULL_SESSION_DAYS` | 30 | Session cookie lifetime. |
| `CULL_SCORER_PATH`, `CULL_EMAIL_TEMPLATES_DIR` | `../demo/score.py`, `../web/emails` | Where the shared scorer and the email templates are. |

## How it works

**Accounts and sign-in.** Passwordless: `POST /cull/api/auth/magic-link` emails a one-time link (30 minutes, stored hashed). The link opens a page on the website whose button posts the token, so mail scanners that open links can't burn it. The session is an httpOnly, SameSite=Lax cookie signed with `SESSION_SECRET`. Cookie-authenticated writes must be JSON (a cross-site form can't send that without a CORS preflight the API never grants). One account per business; users join accounts through memberships, so teammates can be added later without a schema change. No teams UI. Admins are the emails in `CULL_ADMIN_EMAILS`.

**Email in.** `cull/inbound/` defines the adapter interface; Postmark (`postmark.py`) is the implementation, and Mailgun or Cloudflare can be added beside it. The webhook checks the token or basic auth (constant time), the size limit and the rate limits, stores the raw message (attachment bodies dropped) and answers at once; processing runs straight after, in the background, and the worker retries anything stuck. A provider retry of the same message is a no-op. Our own emails coming back through a forwarding rule are ignored, never looped.

**Parsing.** `cull/parsers/`: The Knot and WeddingWire notifications are recognised by sender (or by the sender of a single hand-forwarded message) and read as label and value pairs, whether on one line or in separate HTML cells, then the couple's message up to the footer. Anything else, and any notification the platform parser can't read, goes through `score.py`'s own parser, which handles keyed fields, Gmail and Outlook forwarding markers, email headers, batches and plain messages. Gmail's "confirm forwarding" email is recognised and its code relayed to the vendor. **Both platforms change their emails without notice and neither publishes the format**, so the parsers are built from the known shape and tested on representative fixtures: when the first founding member forwards a real notification, add it to `scripts/fixtures/` as a regression case.

**Scoring.** One implementation: `demo/score.py` is loaded as a module (`cull/scoring.py`), and `web/lib/scorer.ts` is held to it by `demo/parity.mjs` and the tests here. Each arrival rescores the account's retained inquiries as one batch, exactly as a hand audit would, so the duplicate check sees the whole inbox and the dashboard matches an audit of the same inquiries. One addition score.py can't make from a single inbox: if the same wording reaches another vendor **from a different sender**, score.py's own duplicate signal (+3) is added. A couple sending one note to several vendors doesn't count against them. The check uses keyed one-way fingerprints (HMAC of 3-word shingles and of the sender's address), never stored text. If an earlier inquiry's mark changes after it was emailed (a later duplicate, or new settings), the dashboard shows the new mark and notes what was emailed.

**Drafts.** `cull/ai/`: the prompt is a versioned file (`prompts/draft_reply.v1.md`); change the wording in a new version and bump `DRAFT_PROMPT_VERSION`. Each call is logged in `cull.llm_calls` and the logs with the prompt version, model, tokens and latency, never the prompt or the reply. The client has a timeout and the SDK's retries; a refusal, timeout or error marks the draft failed, raises it in the admin queue, and the vendor's email says the draft is late. The worker retries with backoff and emails the draft when it arrives. Drafts never invent prices or availability: those go in [brackets] for the vendor. Em dashes are stripped.

**Email out.** `cull/outbound/`: Postmark in production, `.eml` files in development. Every email is rendered from the kit's templates in `../web/emails/` (`welcome`, `magic-link`, `inquiry`, `notice`, `monthly-report`), with a plain-text part. Only ever to the vendor. The log records kind and recipient, not subjects or bodies (they name couples).

**Stripe.** `cull/billing.py`. The member app's "Pay" button asks the API for a Checkout Session (subscription mode, the founding price, the account id as `client_reference_id` and in metadata, no tax settings), so the subscription is tied to the account. The public Payment Link works too: its `checkout.session.completed` creates or links the account by the buyer's email. Webhooks set the entitlement: active or past due means checked (Stripe keeps retrying a failed card), cancelled or unpaid means not. A cancellation schedules deletion of the inquiries within 7 days. The Stripe account sells other products, so every event is matched to Cull (metadata `product=cull`, the Cull price, or a linked customer) before it changes anything; subscription events that arrive before their checkout wait and are applied once the customer is linked; stale events never undo newer ones. Refunds (30 days, on request) are done in the Stripe Dashboard; the admin view shows who is inside the window.

**Founding offer.** $39 a month for every platform, price locked while the subscription lasts (Stripe keeps the subscription's price), month to month, 30-day refund on request, 20 places. The cap is enforced when a Checkout Session is created; deactivate the Payment Link in Stripe at 20, because code can't cap it. Inquiries forwarded before paying are stored and scored but not drafted or emailed; the ones from the last 14 days are processed when the membership starts.

**Retention** (`cull/retention.py`, matching the site's privacy section): inquiries and their raw emails deleted 90 days after arriving; everything for an account deleted within 7 days of its membership ending; fingerprints deleted after 180 days; unrouted mail, Gmail confirmations and relayed codes after 7 days; expired sign-in tokens after a day; model-call and email logs (no customer text) after a year. Deletes are real (no soft delete), counted in `cull.retention_runs` and an admin event. An admin can also delete an account's data at once for a privacy request.

**Logs.** JSON lines on stdout: ids, counts, codes and timings only. Never inquiry text, names, couples' emails or drafts; exceptions log their type, not their message. The access log records the path without the query string.

**Admin view** (`/admin` on the website): accounts with status, refund window and this month's marks; the review queue (failed drafts, failed emails, unreadable or unrouted mail) with retry; recent activity; model-call and email health; the last retention run.

## Limits

- Rate limits and the worker live in the API process. That is right for one instance; with several, move the counters to Redis and run the worker in one place.
- The cross-vendor duplicate check compares against every fingerprint from the last 180 days in Python. Fine for hundreds of members; beyond that, add MinHash buckets.
- SQLite fsyncs every commit, so locally 30 emails take about 15 seconds to process. Postgres doesn't have this problem.
- Not built: SMS alerts, a teams UI, and a model second opinion on borderline cases (the verdict stays the published rubric, so it can always be explained).

## Standalone image

`Dockerfile` builds Cull on its own (`uvicorn cull.app:app`, migrations on start), for running it outside the shared host. Build from the repository root so the scorer and templates are included: `docker build -f api/Dockerfile -t cull-api .`. It was not built here (no Docker daemon was running).
