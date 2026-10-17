# Lead audit scorer

`score.py` reads a batch of wedding inquiries, checks each one against a published list of warning signs, and writes an HTML lead audit in the Cull Contact Sheet style (`../design/DESIGN.md`). It uses the Python standard library only. It makes no network calls and uses no paid APIs.

The same parser and rubric run in the browser on the website (the free instant audit), ported to TypeScript in `../web/lib/scorer.ts`. The superseded static page `../site/index.html` keeps a JavaScript copy for reference. All three must agree: after changing any of them, run `node demo/parity.mjs` (Node 22.18 or later), which checks every file below plus the fixtures in `fixtures/` and fails on any difference. `cd ../web && npm test` runs the same comparison in Vitest and also checks that the website's sample page renders the same markup as this script.

`audit_report.html` is the sample report built from `sample_inquiries.csv`. All 30 inquiries are invented. Emails use the reserved `example.com/.net/.org` domains, except the throwaway-inbox examples, and phone numbers use the 555-01xx range kept aside for fiction. The vendor, "Dana Reyes Photography", is fictional.

## Run it

```
python3 score.py sample_inquiries.csv \
  --vendor-name Dana --vendor-label "Dana Reyes Photography (fictional)" \
  --category photographer --states OH \
  --spend "The Knot=450" --spend "WeddingWire=129" \
  --period "17 Sep to 16 Oct 2026 (30 days)" \
  --title "Sample lead audit" --sample \
  -o audit_report.html
```

The static site's copy is the same command with `--site-chrome -o ../site/sample-audit.html`. The React site renders the same report itself at build time (`../web/app/sample-audit/page.tsx`), and its Vitest suite fails if the markup drifts from this command's output.

Sample result: 30 inquiries, 13 look real, 4 unclear, 13 likely fake. The platforms' own maths gives $19.30 per inquiry. The real figure is $44.54 per real lead, or $34.06 if every unclear one turns out to be real.

Options:

| Flag | What it does |
|---|---|
| `--vendor-name` | The first name couples would use. Inquiries that use it score as more likely real. |
| `--category` | `photographer`, `venue`, `dj` or `planner`. Used to spot inquiries meant for a different kind of vendor. |
| `--states` | Comma-separated states you serve, e.g. `OH,KY`. |
| `--spend` | What you paid each platform in the period. Repeat per platform. The name must match the `source` column. |
| `--json FILE` | Also write the scored inquiries (with signals), the summary and the per-platform table as JSON. |
| `--drafts N` | How many first-reply drafts to include (default 3). |
| `--sample` | Adds the "this is a sample" banner. |
| `--site-chrome` | Adds the Cull top bar, for the copy published on the website. |
| `--email-out FILE` | Also fills `../email/audit-ready.html` with these results (counts, cost line, contact sheet strip). Pair with `--report-link URL` and `--email-first-name`. You still write `{{your_notes}}` and the address placeholders by hand. |

## Input formats

One parser handles all of these, in Python and in the browser.

**CSV export** (any `.csv`), or a **spreadsheet paste** (tab-separated), with a header row that includes a message column. Recognised headers, case and spacing ignored: `id`; `received at`, `received`, `date received`, `submitted`, `created`, `sent`; `source`, `platform`, `lead source`; `name`, `full name`, `couple`, `client`, or `first name` plus `last name`; `email`, `email address`, `e-mail`; `phone`, `phone number`, `mobile`, `cell`; `wedding date`, `event date`, `date`; `location`, `venue`, `city`, `event location`; `guests`, `guest count`, `number of guests`; `budget`, `estimated budget`; `message`, `inquiry`, `comments`, `notes`, `details`. Other columns are ignored.

**Pasted text** (`.txt`, or anything pasted on the site):
- Inquiries separated by a line of `---` (or `===`, `***`, `___`), or by Gmail and Outlook forwarding markers (`---------- Forwarded message ---------`, `-----Original Message-----`, `Begin forwarded message:`). A cover note above the first forwarded email is dropped.
- `Key: value` lines using the names above. `Message:` takes everything after it. Without a `Message:` line, the unlabelled lines are the message.
- A new `Name:`, `Received:`, `Source:` or `Id:` line after a message starts the next inquiry, so pasted notifications work without separators.
- Email headers (`From: Name <address>`, `Date:` or `Sent:` with a time, `Subject:`, `To:`) fill in the sender, address and received date. A `From:` on The Knot, WeddingWire, Zola, Thumbtack or Here Comes The Guide sets the platform instead.
- Plain messages with no labels at all: one inquiry per blank-line-separated paragraph.
- Quoted reply markers (`> `) are removed. Missing email and phone are picked up from the message text if present. Platform names are normalised (`theknot`, `The Knot`, `knot` all become `The Knot`).

**Plain messages skip two checks.** A message pasted with no form fields at all (no labelled lines, only headers or text) never had a date, location, guest count, budget or contact field to check, so the missing-details, all-basics and no-contact signals are not applied to it, and the report says how many were treated this way.

Dates are read as `2027-06-12`, `6/12/2027`, `6/12/27`, `June 12, 2027`, `Jun 12 2027`, `12 June 2027` or `Saturday, June 12, 2027`. Received times may carry a time and time zone (`Oct 5, 2026 at 9:14 AM EDT`). A location ending in a two-letter state (`Columbus, OH`) enables the service-area check. A location with a place name before the city (`Hayes Hall, Columbus, OH`) counts as a specific detail.

## The rubric

Points add up. 4 or more is "likely fake", 0 or less is "looks real", and 1 to 3 is "unclear".

| Signal | Points |
|---|---|
| Throwaway email domain | +3 |
| Phone number spelled out in words | +3 |
| Payment or personal-details request (cheque, overpay, pay another vendor, bank or home details) | +3 |
| Pushes the chat to WhatsApp, Telegram or text | +3 |
| Asks you to download an app or "secure meeting" software | +3 |
| Nearly identical to another inquiry in the batch (3-word shingles, Jaccard 0.5 or more) | +3 |
| Asks for services another kind of vendor provides | +2 |
| Wedding date before the inquiry date | +2 |
| Month in the message differs from the form date | +2 |
| "Money is no object" or offers to pay everything up front | +2 |
| No email and no phone | +2 |
| 3 or 4 of date, location, guests, budget blank | +2 |
| 2 of them blank | +1 |
| Generic greeting ("Hello Photographer", "Dear vendor", "Greetings") | +1 |
| Template phrasing ("kindly", "reply me", "need your service") | +1 |
| Email address with 4 or more digits in a row | +1 |
| Under 15 words | +1 |
| Location outside your states | +1 |
| Uses your name | -2 |
| Names a venue, your blog, gallery or Instagram, or a referrer | -1 |
| Date, location, guests and budget all filled in | -1 |

The signals come from the warning signs vendors and the platforms already describe: [WeddingPro's guide to spotting fake leads](https://pros.weddingpro.com/blog/how-to-spot-fake-lead-wedding-scam), [Loverly's guide for vendors](https://loverly.com/planning/how-to/how-wedding-vendors-can-spot-scammy-inquiries), and vendor reviews on Trustpilot that mention phone numbers spelled out in words.

Every weight and word list sits at the top of `score.py` so it can be read and tuned in one place.

## Limits

- It is a screening score from public warning signs. It is not proof, and a real couple can trip a sign (a typo in the year, a misread vendor category).
- Duplicate detection only sees the batch it is given. In the product, the same check runs across every vendor's inbox, which is where most of its value comes from.
- The reply drafts here are a fixed template. The product would write them in the vendor's own voice from their packages.
- It does not know which leads became bookings, so it reports cost per real lead. Cost per booking needs the vendor to tell us which leads booked.
