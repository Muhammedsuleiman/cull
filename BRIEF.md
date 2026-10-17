# Pre-sell brief: lead checker and first-reply drafts for US wedding vendors

Name: **Cull**, chosen 17 Oct 2026 (see `names.md`). Site domain `usecull.com`, sending domain `trycull.com`, neither bought yet. Nothing in this folder has been sent, posted, deployed, bought or registered. Every outward step below waits for Subomi's approval.

Source research: `~/Desktop/web-niche-research/01_small_business.md`, candidate #1. Quotes and figures used on the site were re-checked against their sources on 16 to 17 October 2026.

## 1. The offer

**Who:** US wedding photographers, venues, DJs and planners who pay The Knot or WeddingWire for a listing. The Knot runs about [$50 to $150 a month in rural markets, $200 to $450 in mid-size cities and $500 to $1,200+ in major metros](https://planning.wedding/is-the-knot-worth-it-for-vendors), usually on 12-month contracts. WeddingWire starts around [$125 to $150 a month](https://planning.wedding/weddingwire-listing-cost).

**Their problem:** they pay every month, a large share of what arrives looks like bots or scams, and they can't easily tell what a real lead costs them. Evidence: [Trustpilot reviews of WeddingWire (1.4 stars) and The Knot (3.4 stars)](https://www.trustpilot.com/review/www.weddingwire.com) full of "mostly bots" complaints, a [putative class action filed April 2025](https://www.mealeys.com/mealeys/articles/2331884), [Senator Grassley's letters to the FTC](https://www.aol.com/articles/republican-senator-wants-investigation-popular-145815916.html) (March and October 2025, nearly 200 allegations), and The New Yorker's April 2025 piece ([summary](https://floranext.com/are-fake-brides-wasting-florists-time-what-you-need-to-know/)). The Knot [denies it](https://pros.weddingpro.com/blog/news-and-events/taking-action-on-feedback) and says under 1% of 2024 leads were marked spam by vendors. That disagreement is itself the opening: vendors don't trust the seller of the leads to grade them.

**The product:** score each inquiry as looks real, unclear or likely fake, with the reasons shown; show the true cost per real lead per platform; and draft a fast, personal first reply to the real ones.

**Price:**
- Founding member: **$39 a month**, every platform included, locked for as long as they stay, month to month, refund guarantee. Capped at 20 vendors.
- Planned list price after the test: $39 a month for one platform, $79 for several (the range in the research).

Why $39 for the test: it is the bottom of the research range, under a third of the cheapest WeddingWire plan, and about the same as HoneyBook's entry tier ([$36 a month](https://schedulingkit.com/pricing-guides/honeybook-pricing)). A low, flat price keeps price out of the experiment. The test is meant to answer "will a stranger pay at all", and price can be tested afterwards on non-founding members.

## 2. The pre-sell mechanic

**Hook: the free lead audit.** The vendor forwards or pastes their last 30 inquiries and says what they pay each platform. Within 24 hours they get a report showing looks real, unclear and likely fake with reasons, plus cost per real lead set beside the cost per inquiry the platform quotes.

**On the site the audit is also instant.** The website (`web/`, which replaced the static `site/index.html`) runs the same rubric as `demo/score.py` in the visitor's browser: they paste or upload their inquiries and see their contact sheet straight away, with nothing uploaded. The hand-run audit by email stays for vendors who would rather forward than paste, and for the outreach emails. One consequence for the test: because nothing leaves the browser and the site has no analytics, in-browser audits cannot be counted. The kill/keep table counts hand-audit requests and payments only. If a count of in-browser runs is wanted, that needs an analytics decision first, and the privacy section must change to match.

**Conversion: the paid founding-member plan with a refund guarantee.** Offered once the report has been delivered, and only if they respond positively. It is never pushed in the report itself.

### Why this mechanic

- **The audit gets past the trust gate.** These buyers are angry about paying for something that didn't work, and they are being pitched by a stranger. A free audit asks for two minutes and no card, and gives them something they keep. Their own numbers are far more convincing than anything on a landing page.
- **The audit is also the research.** Each one tells us how much of a real vendor's inbox actually looks fake. If the audits show mostly real leads, the core claim is wrong, and we learn that in a week instead of after building.
- **Only payment measures willingness to pay.** Waitlists and "I'd use that" replies don't predict revenue. A card payment does. Asking for money during the test is the whole point of a pre-sell.
- **The refund guarantee makes paying early fair.** The automatic version doesn't exist yet, and these vendors have been locked into 12-month contracts that didn't deliver. A 30-day no-questions refund plus an automatic full refund if the automatic version misses `{{LAUNCH_DATE}}` removes their risk without weakening the signal. Someone who pays and doesn't ask for a refund is a real yes.
- **The founding price and the cap of 20 give an honest reason to act now.** The cap is real: during the founding period every inquiry is checked by hand, and one person can't do that for more than about 20 vendors.
- **Value comes before the ask.** The paid offer only appears after they have seen their report, which keeps the outreach credible and makes the conversion rate a clean read on the product.

## 3. What a founding member gets on day 1

On the day they pay:
1. **A welcome email from Subomi** with their own forwarding address (for example `dana@in.usecull.com`) and step-by-step forwarding-rule instructions for Gmail and Outlook. The forwarding address can be a plain mailbox or alias at first.
2. **Their full audit**, if they haven't had one yet, plus a one-page cost-per-real-lead summary they can use at contract renewal or when asking a platform for credit.
3. **Live scoring of new inquiries.** Every forwarded inquiry is scored with the reasons, and real ones come back with a short first-reply draft in the vendor's voice, built from their packages and a couple of their past replies. Until `{{LAUNCH_DATE}}` this is done by hand with `demo/score.py` plus a written check, returned within 2 hours between 9am and 9pm Eastern. After launch it is automatic and takes under a minute.
4. **Nothing is sent to couples automatically.** The vendor copies, edits and sends.
5. **A monthly report** per platform: real, unclear, likely fake, and cost per real lead.

The automatic version (inbound email address, parser for The Knot, WeddingWire and Zola notification formats, the rubric, an LLM for borderline cases and drafts, SMS ping) is roughly 1 to 2 weeks of build. It only starts if the test hits the keep line.

## 4. Kill / keep criteria (10 to 14 day test)

Counted at the end of day 14, with a check-in at day 7.

| Metric | Kill | Extend 7 days with one change | Keep and build |
|---|---|---|---|
| Audit requests (email + community) | under 2% of delivered emails, or fewer than 6 in total | 6 to 14 | 15 or more |
| Paid founding members still paid at day 14 (net of refunds) | 0, after at least 10 audits delivered | 1 to 2 | 3 or more |
| Share of inquiries marked likely fake (median across audits) | under 15% (the fake-lead framing is wrong) | 15% to 25% | 25% or more in most audits |

Rules:
- **Keep** needs the paid line and at least one of the other two.
- **Kill** if any kill condition holds and nothing reaches keep. Write a short note on what was learned and park it.
- **Extend** means changing exactly one thing for 7 more days: the segment (for example venues instead of photographers), the hook (lead with "cost per real lead" instead of "bots"), or the price ($29).
- **Day 7 check:** if there are zero audit requests and under 2% replies of any kind from the first ~130 emails, rewrite email 1 before sending more.
- **Health stops at any time:** bounce rate over 5%, or more than one spam complaint. Pause, clean the list, and fix the setup before continuing.

For scale: the research's own funnel (0.75% audit rate, 30% of audits converting) would produce only about 2 audits from 320 emails. If rates are anywhere near that low, the test is telling us cold email can't carry this at a viable cost, and that is a valid kill.

## 5. Daily sending plan

**Before day 1 (setup, all needing Subomi's approval):**
- Buy the brand domain (`usecull.com`) and the separate sending domain (`trycull.com`) so cold email can't damage the main one. Both were unregistered at the .com registry on 16 Oct 2026 (23:34 UTC).
- Set up two inboxes on the sending domain under Subomi's name, with SPF, DKIM and DMARC. Send a few normal emails from each for several days before cold sending.
- Fill the placeholders: `{{BUSINESS_ADDRESS}}`, `{{AUDIT_EMAIL}}`, `{{CONTACT_EMAIL}}`, `{{STRIPE_PAYMENT_LINK}}` (a $39/month subscription link in Subomi's Stripe), `{{LAUNCH_DATE}}`.
- Deploy `web/` (the Next.js site: landing page plus `/sample-audit`) to the brand domain. Steps are in `DEPLOY.md`.
- Set up a simple tracker (a spreadsheet works): lead, sent dates, replies, audit requested, audit sent, paid, refunded, unsubscribed. Add `suppression.csv`.

**During the test.** Sending happens Monday to Friday, 9 to 11am in the vendor's time zone, when vendors are doing admin rather than shooting weekend weddings. Weekends are for audits and replies only.

| Day | New first emails | Follow-ups | Other work |
|---|---|---|---|
| 1 (Mon) | 15 | 0 | Research 25 more leads |
| 2 (Tue) | 15 | 0 | Research 25 more leads |
| 3 (Wed) | 25 | 0 | Research 30 more leads. Post the free-audit offer in one wedding-pro Facebook group that allows it (Subomi's account) |
| 4 (Thu) | 25 | 15 (FU1 to day 1) | Research 30 more leads |
| 5 (Fri) | 40 | 15 (FU1 to day 2) | Research 30 more leads |
| 6 to 7 (weekend) | 0 | 0 | Run audits. Day 7 check-in |
| 8 (Mon) | 40 | 25 (FU1 to day 3) | Research 30 more leads |
| 9 (Tue) | 40 | 25 + 15 FU2 | Research 30 more leads. Second community post in a different group |
| 10 (Wed) | 40 | 40 + 15 FU2 | Research 30 more leads |
| 11 (Thu) | 40 | 40 + 25 FU2 | |
| 12 (Fri) | 40 | 40 + 25 FU2 | Last new emails |
| 13 to 14 (weekend) | 0 | 0 | Finish audits, count, decide |

That is about 320 first emails across 10 sending days, with each inbox staying under about 50 sends a day including follow-ups. Follow-ups that fall after day 12 still go out on days 15 to 17. Their replies count towards the decision if they arrive before it is written up.

**Leads needed:** about 320. `leads.csv` holds the first 75 (22 photographers, 19 venues, 16 DJs, 18 planners across 52 US cities). 60 of them have a business email published on the vendor's own site. The other 15 only offer a contact form, so they need a decision (see section 8).

Notes on `leads.csv`:
- Every email was read on the vendor's own site, and 57 of the 60 were re-checked automatically afterwards. The other 3 were confirmed by a second fetch, and one wrong address was corrected. No email was guessed.
- **Listing evidence:** The Knot and WeddingWire block automated fetches, so evidence is the storefront URL from the vendor's own site or from search results. That proves a listing exists. It does not prove a *paid* tier, and nobody can see that from outside. In 9 Northeast/Midwest rows only a category page was found, and the column says so. Treat review counts and awards as signs of an invested listing.
- **Before sending:** The Mill at Fine Creek's address is labelled for media and press, and bmerry events and Landfall Designs have only 4 to 5 Knot reviews. Six weak rows were dropped: one possibly inactive vendor, three with no website or no contact, one whose email could not be confirmed, and one with no contact page. The rest come from the same method at about 25 to 30 a day: take vendor names from The Knot or WeddingWire listings, then use only the business email published on the vendor's own website. No scraping of The Knot (it may breach their terms), no guessing emails, no bought lists.

**Effort:** personalising and sending 40 emails a day by hand is about 2 hours. Each audit takes about 20 to 30 minutes to run, check and write up.

## 6. Running an audit (concierge workflow)

1. Copy the inquiries into the CSV or text format in `demo/README.md`.
2. Run `python3 demo/score.py their_inquiries.csv --vendor-name <first name> --category <type> --states <XX> --spend "The Knot=<amount>" ...`.
3. Read every result. Correct anything the rules got wrong, and note the correction so the rules improve.
4. Send the HTML report with two or three plain sentences on what stood out. Add `--email-out email.html --report-link <where the report is>` to the command in step 2 and `score.py` fills `email/audit-ready.html` with their numbers and contact sheet; write the sentences into `{{your_notes}}`. No paid-plan pitch in that email.
5. Log the counts in the tracker, then delete their raw inquiries 30 days after sending, as the privacy section promises.

## 7. Risks and guardrails

- **Legal tone.** Never state as fact that a specific inquiry is fake. The report says "likely fake" and shows reasons, and it tells vendors to use each platform's own refund terms. The site quotes public reviews with links and gives The Knot's denial alongside them.
- **No affiliation implied.** The site and emails say plainly that Cull is independent.
- **Privacy.** Vendors send other people's personal details. Collect the minimum, never contact couples, delete on the published schedule, and pick an LLM provider whose API terms don't allow training on inputs before writing that claim live.
- **Platform response.** The Knot has promised more spam filtering and AI auto-replies. The answer is independence plus cost per real lead across all platforms, which no single platform will report honestly about itself.
- **Seasonality.** Inquiries peak from winter into spring, so an October to November test runs into rising volume, which is good timing.

## 8. Decisions for Subomi

1. **Name:** decided: Cull. Approve buying `usecull.com` and `trycull.com`, after the trademark check in `names.md`.
2. **Postal address for CAN-SPAM:** a US virtual mailbox or PO box, or his real address. A US address will likely help trust with this audience.
3. **Hand-checking hours:** the site promises a 2-hour turnaround between 9am and 9pm Eastern for founding members, which is 2pm to 2am in Lagos. Keep it, shorten the window, or change it to "same day".
4. **`{{LAUNCH_DATE}}`:** the automatic version's go-live date, which triggers automatic refunds if missed. Suggest test end plus 3 weeks.
5. **Using his name:** the site and emails say "I'm Subomi, an independent software developer." Approve, or choose another sign-off.
6. **LLM provider for reply drafts**, which must be one with no-training API terms, before the privacy section goes live.
7. **Facebook group posts** from his account (two in the plan). Optional.
8. **Stripe payment link** for $39 a month.
9. **Contact-form-only vendors (15 of 75):** skip them, or send the same short message through their website form by hand. Forms are their published business channel, but this is slower and harder to track.
10. **Approve the copy** in `web/app/` and `outreach.md`, and the lead list, before anything is sent.
